# -*- coding: utf-8 -*-
"""
受限代码转译器：Python / C++ / Java -> JavaScript（QuickJS 兼容子集）
只支持纯算法逻辑（变量、运算、if/for/while、函数、print 输出），
不支持 GUI、库调用、指针、类继承等，遇到不支持语法返回带行号的错误。
"""
import re


# ---------------- 通用工具 ----------------

def strip_comments_c(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    lines = []
    for ln in src.split("\n"):
        i = ln.find("//")
        lines.append(ln[:i] if i >= 0 else ln)
    return "\n".join(lines)


def expr_js(expr):
    """表达式翻译：Python 运算符 -> JS"""
    e = expr.strip()
    e = re.sub(r"\bTrue\b", "true", e)
    e = re.sub(r"\bFalse\b", "false", e)
    e = re.sub(r"\bNone\b", "null", e)
    e = re.sub(r"\bis\s+not\s+None\b", "!== null", e)
    e = re.sub(r"\bis\s+None\b", "=== null", e)
    e = re.sub(r"\bnot\b", "!", e)
    e = re.sub(r"\band\b", "&&", e)
    e = re.sub(r"\bor\b", "||", e)
    e = re.sub(r"\b//\b", "/", e)
    e = re.sub(r"\bMath\.floor\(([^()]*)\)/", "Math.floor($1/", e)
    e = re.sub(r"([A-Za-z_][\w.]*)\s*//\s*([^,;)\s]+)", r"Math.floor(\1/\2)", e)
    return e


def println_js(args):
    if not args:
        return "__out += '\\n';"
    parts = []
    for a in args:
        parts.append("String(%s)" % a)
    return "__out += (%s) + '\\n';" % (" + ' ' + ".join(parts) if len(parts) > 1 else parts[0])


def print_js(args):
    if not args:
        return "/* print() */"
    parts = []
    for a in args:
        parts.append("String(%s)" % a)
    return "__out += %s;" % (" + ' ' + ".join(parts) if len(parts) > 1 else parts[0])


def len_js(e):
    return re.sub(r"\blen\(([^()]*)\)", r"\1.length", e)


# ---------------- Python -> JS ----------------

def py_to_js(src):
    out = []
    errors = []
    warnings = []
    stack = []  # (indent, keyword)
    seen = {}   # 函数名 -> set(已声明变量)
    cur_scope = None

    def close_to(indent):
        while stack and indent <= stack[-1][0]:
            out.append("}")
            stack.pop()

    lines = src.replace("\r", "").split("\n")
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        content = line.strip()

        if content.startswith("import ") or content.startswith("from "):
            errors.append("第%d行: 不支持 import（设备无库）" % i)
            continue
        if content.startswith("class "):
            errors.append("第%d行: 不支持 class 定义" % i)
            continue
        if content.startswith("lambda"):
            errors.append("第%d行: 不支持 lambda" % i)
            continue
        if re.match(r"^try\b|^except\b|^finally\b|^with\b|^yield\b|^async\b|^await\b|^global\b|^nonlocal\b", content):
            errors.append("第%d行: 不支持关键字 %s" % (i, content.split()[0]))
            continue

        close_to(indent)

        if content.endswith(":"):
            head = content[:-1].strip()
            if re.match(r'^if\s+__name__\s*(==|in)\s*[\'"]__main__[\'"]\s*$', head):
                stack.append((indent, "main"))
                continue
            if head == "else" or head.startswith("elif "):
                if head == "else":
                    out.append("} else {")
                else:
                    cond = expr_js(len_js(head[5:]))
                    out.append("} else if (%s) {" % cond)
                stack.append((indent, "if"))
            elif head.startswith("if "):
                cond = expr_js(len_js(head[3:]))
                out.append("if (%s) {" % cond)
                stack.append((indent, "if"))
            elif head.startswith("while "):
                cond = expr_js(len_js(head[6:]))
                out.append("while (%s) {" % cond)
                stack.append((indent, "while"))
            elif head.startswith("for "):
                inner = head[4:].strip()
                m = re.match(r"([A-Za-z_]\w*)\s+in\s+(.+)$", inner)
                if not m:
                    errors.append("第%d行: 无法解析 for 语句" % i)
                    continue
                var, it = m.group(1), m.group(2).strip()
                rm = re.match(r"range\s*\(\s*([^,()]*?)(?:\s*,\s*([^,()]*?))?(?:\s*,\s*([^,()]*?))?\s*\)\s*$", it)
                if rm:
                    a, b, c = rm.group(1), rm.group(2), rm.group(3)
                    if b is None:
                        out.append("for (let %s = 0; %s < %s; %s++) {" % (var, var, a, var))
                    elif c is None:
                        out.append("for (let %s = %s; %s < %s; %s++) {" % (var, a, var, b, var))
                    else:
                        out.append("for (let %s = %s; %s < %s; %s += %s) {" % (var, a, var, b, var, c))
                else:
                    out.append("for (const %s of %s) {" % (var, it))
                stack.append((indent, "for"))
            elif head.startswith("def "):
                m = re.match(r"def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*$", head)
                if not m:
                    errors.append("第%d行: 无法解析函数定义" % i)
                    continue
                fname, params = m.group(1), m.group(2).strip()
                plist = [p.strip().split("=")[0].strip() for p in params.split(",") if p.strip()]
                out.append("function %s(%s) {" % (fname, ", ".join(plist)))
                stack.append((indent, "def"))
                cur_scope = fname
                seen.setdefault(fname, set())
            else:
                errors.append("第%d行: 无法识别的语句块 '%s'" % (i, content))
            continue

        # 普通语句
        if content.startswith("print(") and content.endswith(")"):
            args = [len_js(expr_js(a.strip())) for a in content[6:-1].split(",") if a.strip()]
            out.append(println_js(args))
            continue
        if re.match(r'^print\s*\(\s*\)\s*$', content):
            out.append("__out += '\\n';")
            continue
        if content.startswith("return "):
            out.append("return %s;" % expr_js(len_js(content[7:])))
            continue
        if content.startswith("break"):
            out.append("break;")
            continue
        if content.startswith("continue"):
            out.append("continue;")
            continue
        if content.startswith("pass"):
            out.append(";")
            continue

        m = re.match(r"([A-Za-z_]\w*)\s*=\s*(.+)$", content)
        if m:
            var, val = m.group(1), m.group(2).strip()
            val = expr_js(len_js(val))
            if re.match(r"^[A-Za-z_]\w*\.append\s*\((.+)\)\s*$", val):
                val = re.sub(r"^([A-Za-z_]\w*)\.append\s*\((.+)\)\s*$", r"\1.push(\2)", val)
            scope = cur_scope if cur_scope else "__global__"
            if var not in seen.setdefault(scope, set()):
                out.append("let %s = %s;" % (var, val))
                seen[scope].add(var)
            else:
                out.append("%s = %s;" % (var, val))
            continue

        m = re.match(r"([A-Za-z_]\w*)\.append\s*\((.+)\)\s*$", content)
        if m:
            out.append("%s.push(%s);" % (m.group(1), expr_js(len_js(m.group(2)))))
            continue

        m = re.match(r"([A-Za-z_]\w*)\[([^\]]+)\]\s*=\s*(.+)$", content)
        if m:
            out.append("%s[%s] = %s;" % (m.group(1), expr_js(m.group(2)), expr_js(len_js(m.group(3)))))
            continue

        if re.match(r"^[A-Za-z_]\w*\s*\(", content) and content.endswith(")"):
            out.append("%s;" % len_js(expr_js(content)))
            continue

        if re.search(r"[-+*/%<>=!&|^~]", content):
            out.append("%s;" % expr_js(len_js(content)))
            continue

        errors.append("第%d行: 无法翻译 '%s'" % (i, content))

    while stack:
        out.append("}")
        stack.pop()

    return "\n".join(out), errors, warnings


# ---------------- C++ -> JS ----------------

def cpp_to_js(src):
    src = strip_comments_c(src)
    errors = []
    out = []
    seen = set()
    cur_scope = None
    in_main = False
    depth = 0

    lines = src.split("\n")
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            continue
        if re.match(r"^using\s+namespace", line):
            continue
        if line.startswith("int main(") or line.startswith("void main("):
            in_main = True
            depth = 1
            out.append("function main() {")
            continue
        if line.startswith("return 0"):
            continue
        if line == "}" and in_main:
            if depth > 0:
                depth -= 1
                out.append("}")
                if depth == 0:
                    in_main = False
            continue
        if line.startswith("printf("):
            m = re.match(r'printf\s*\(\s*"((?:[^"\\]|\\.)*)"\s*(?:,\s*(.*))?\)\s*;?\s*$', line)
            if m:
                fmt = m.group(1)
                args = [a.strip() for a in (m.group(2) or "").split(",") if a.strip()]
                # 构造拼接
                parts = []
                buf = []
                ai = 0
                for tok in re.findall(r"%[dfsc]", fmt) + [None]:
                    pass
                toks = re.split(r"(%[dfsc]|%%)", fmt)
                for t in toks:
                    if t in ("%d", "%f", "%s", "%c"):
                        if buf:
                            parts.append("'" + "".join(buf) + "'")
                            buf = []
                        parts.append("String(%s)" % (args[ai] if ai < len(args) else "''"))
                        ai += 1
                    elif t == "%%":
                        buf.append("%")
                    else:
                        buf.append(t)
                if buf:
                    parts.append("'" + "".join(buf) + "'")
                expr = " + ".join(parts) if parts else "''"
                out.append("__out += %s;" % expr)
                continue
            errors.append("第%d行: 无法解析 printf" % i)
            continue
        if re.match(r"^std::cout\s*<<", line) or re.match(r"^cout\s*<<", line):
            body = line.split("<<", 1)[1].strip()
            if body.endswith(";"):
                body = body[:-1]
            body = body.replace("endl", "'\\n'").replace("std::endl", "'\\n'")
            args = [a.strip() for a in body.split("<<")]
            parts = []
            for a in args:
                if a.startswith('"') and a.endswith('"'):
                    parts.append(a)
                elif a == "'\\n'":
                    parts.append(a)
                else:
                    parts.append("String(%s)" % a)
            out.append("__out += %s;" % " + ".join(parts) if parts else "''")
            continue
        if line.startswith("std::cin") or line.startswith("cin"):
            errors.append("第%d行: 不支持 cin 输入（设备无键盘）" % i)
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s+([A-Za-z_]\w*)(\s*\[[^\]]*\])?\s*(=.*)?;?\s*$", line)
        if m and m.group(1) in ("int", "double", "float", "long", "char", "bool", "string", "auto"):
            var = m.group(2)
            init = m.group(4)
            if init:
                init = init[1:].strip().rstrip(";")
                if var not in seen:
                    out.append("let %s = %s;" % (var, init))
                    seen.add(var)
                else:
                    out.append("%s = %s;" % (var, init))
            else:
                out.append("let %s;" % var)
                seen.add(var)
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+);?\s*$", line)
        if m:
            val = m.group(2).rstrip(";").strip()
            if m.group(1) not in seen:
                out.append("let %s = %s;" % (m.group(1), val))
                seen.add(m.group(1))
            else:
                out.append("%s = %s;" % (m.group(1), val))
            continue
        m = re.match(r"^(?:int|void|double|float|long|char|bool|string|auto)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{?\s*$", line)
        if m:
            params = [p.strip().split(" ")[-1].strip() for p in m.group(2).split(",") if p.strip()]
            depth = 1
            out.append("function %s(%s) {" % (m.group(1), ", ".join(params)))
            cur_scope = m.group(1)
            seen = set()
            continue
        m = re.match(r"^if\s*\((.*)\)\s*\{(.*)\}\s*;?\s*$", line)
        if m:
            out.append("if (%s) { %s }" % (m.group(1), m.group(2)))
            continue
        m = re.match(r"^if\s*\((.*)\)\s*([^;{]+);\s*$", line)
        if m:
            out.append("if (%s) { %s; }" % (m.group(1), m.group(2)))
            continue
        if line.startswith("if ") or line.startswith("if("):
            m = re.match(r"^if\s*\((.*)\)\s*\{?$", line)
            if m:
                depth += 1
                out.append("if (%s) {" % m.group(1))
                continue
        if line.startswith("while ") or line.startswith("while("):
            m = re.match(r"^while\s*\((.*)\)\s*\{?$", line)
            if m:
                depth += 1
                out.append("while (%s) {" % m.group(1))
                continue
        if line.startswith("for ") or line.startswith("for("):
            m = re.match(r"^for\s*\((.*)\)\s*\{?$", line)
            if m:
                body = re.sub(r"\bint\s+([A-Za-z_]\w*)", r"let \1", m.group(1))
                depth += 1
                out.append("for (%s) {" % body)
                continue
        if line == "else" or line == "else {":
            depth += 1
            out.append("} else {")
            continue
        m = re.match(r"^else\s+if\s*\((.*)\)\s*\{?$", line)
        if m:
            depth += 1
            out.append("} else if (%s) {" % m.group(1))
            continue
        if line.startswith("return ") and not in_main:
            out.append("return %s;" % line[7:].rstrip(";"))
            continue
        if line == "}":
            if depth > 0:
                depth -= 1
                out.append("}")
                if depth == 0:
                    cur_scope = None
            continue
        if line.startswith("else if"):
            m = re.match(r"^else\s+if\s*\((.*)\)\s*\{?$", line)
            if m:
                out.append("} else if (%s) {" % m.group(1))
                continue
        if re.match(r"^[A-Za-z_]\w*\[", line):
            out.append(line.rstrip(";") + ";")
            continue
        if re.search(r"[\*&]|\bnew\b|\bclass\b|\bvector\b|\btemplate\b|\bstruct\b|\bnamespace\b", line):
            errors.append("第%d行: 不支持 C++ 高级特性 '%s'" % (i, line[:40]))
            continue
        errors.append("第%d行: 无法翻译 '%s'" % (i, line[:40]))

    return "\n".join(out), errors, []


# ---------------- Java -> JS ----------------

def java_to_js(src):
    src = strip_comments_c(src)
    errors = []
    out = []
    seen = set()
    in_main = False
    depth = 0

    lines = src.split("\n")
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("import ") or line.startswith("package "):
            continue
        if re.match(r"^public\s+class\s+\w+", line):
            continue
        if line == "}" or line == "};":
            if depth > 0:
                depth -= 1
                out.append("}")
                if depth == 0:
                    in_main = False
            continue
        if re.match(r"^public\s+static\s+void\s+main\s*\([^)]*\)\s*\{?$", line):
            in_main = True
            depth = 1
            out.append("function main() {")
            continue
        if line.startswith("System.out.println("):
            inner = line[len("System.out.println("):].rstrip(");")
            out.append("__out += (%s) + '\\n';" % inner)
            continue
        if line.startswith("System.out.print("):
            inner = line[len("System.out.print("):].rstrip(");")
            out.append("__out += %s;" % inner)
            continue
        m = re.match(r"^(int|double|float|long|short|char|boolean|String|byte)\s+([A-Za-z_]\w*)\s*(=.*)?;?$", line)
        if m:
            var = m.group(2)
            init = m.group(3)
            if init:
                init = init[1:].strip().rstrip(";")
                if var not in seen:
                    out.append("let %s = %s;" % (var, init))
                    seen.add(var)
                else:
                    out.append("%s = %s;" % (var, init))
            else:
                out.append("let %s;" % var)
                seen.add(var)
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+);?$", line)
        if m:
            val = m.group(2).rstrip(";")
            if m.group(1) not in seen:
                out.append("let %s = %s;" % (m.group(1), val))
                seen.add(m.group(1))
            else:
                out.append("%s = %s;" % (m.group(1), val))
            continue
        m = re.match(r"^if\s*\((.*)\)\s*\{?$", line)
        if m:
            depth += 1
            out.append("if (%s) {" % m.group(1))
            continue
        m = re.match(r"^while\s*\((.*)\)\s*\{?$", line)
        if m:
            depth += 1
            out.append("while (%s) {" % m.group(1))
            continue
        m = re.match(r"^for\s*\((.*)\)\s*\{?$", line)
        if m:
            body = re.sub(r"\bint\s+([A-Za-z_]\w*)", r"let \1", m.group(1))
            depth += 1
            out.append("for (%s) {" % body)
            continue
        if line == "else {" or line == "else":
            depth += 1
            out.append("} else {")
            continue
        m = re.match(r"^else\s+if\s*\((.*)\)\s*\{?$", line)
        if m:
            depth += 1
            out.append("} else if (%s) {" % m.group(1))
            continue
        m = re.match(r"^public\s+static\s+([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{?$", line)
        if m:
            params = [p.strip().split(" ")[-1].strip() for p in m.group(3).split(",") if p.strip()]
            depth = 1
            out.append("function %s(%s) {" % (m.group(2), ", ".join(params)))
            continue
        m = re.match(r"^private\s+static\s+([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{?$", line)
        if m:
            params = [p.strip().split(" ")[-1].strip() for p in m.group(3).split(",") if p.strip()]
            depth = 1
            out.append("function %s(%s) {" % (m.group(2), ", ".join(params)))
            continue
        if line.startswith("return ") and not in_main:
            out.append("return %s;" % line[7:].rstrip(";"))
            continue
        if line == "{":
            depth += 1
            out.append("{")
            continue
        if re.search(r"\bnew\b|\btry\b|\bcatch\b|\bthrow\b|\binterface\b|\babstract\b|\bextends\b|\bimplements\b|\bList\b|\bMap\b|\bArrayList\b", line):
            errors.append("第%d行: 不支持 Java 高级特性 '%s'" % (i, line[:40]))
            continue
        if re.match(r"^[A-Za-z_]\w*\[", line) or re.match(r"^[A-Za-z_]\w*\s*\(", line):
            out.append(line.rstrip(";") + ";")
            continue
        errors.append("第%d行: 无法翻译 '%s'" % (i, line[:40]))

    return "\n".join(out), errors, []


# ---------------- 入口 ----------------

EXT_MAP = {
    ".py": ("Python", py_to_js),
    ".cpp": ("C++", cpp_to_js),
    ".cc": ("C++", cpp_to_js),
    ".cxx": ("C++", cpp_to_js),
    ".h": ("C/C++", cpp_to_js),
    ".c": ("C", cpp_to_js),
    ".java": ("Java", java_to_js),
}


def translate_file(path):
    ext = _ext(path)
    info = EXT_MAP.get(ext)
    if not info:
        return None, ["不支持的文件类型 %s" % ext], []
    lang, fn = info
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        src = f.read()
    js, errors, warnings = fn(src)
    if errors:
        return None, errors, warnings
    js = re.sub(r"function main\(\) \{", "function __main() {", js)
    wrapped = ("let __out = '';\n"
               "function main() {\n"
               "  __main();\n"
               "  return __out;\n"
               "}\n"
               "%s") % js
    return wrapped, [], warnings


def _ext(path):
    import os
    return os.path.splitext(path)[1].lower()


def _indent(body):
    if not body:
        return "  ;"
    return "\n".join(("  " + ln if ln else ln) for ln in body.split("\n"))