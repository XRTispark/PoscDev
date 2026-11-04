// 测试代码：点击屏幕计算并显示结果
function main() {
  var n = 7;
  var out = '';
  for (var i = 1; i <= n; i++) {
    if (i % 3 === 0 && i % 5 === 0) out += 'FizzBuzz\n';
    else if (i % 3 === 0) out += 'Fizz\n';
    else if (i % 5 === 0) out += 'Buzz\n';
    else out += i + '\n';
  }
  return out;
}