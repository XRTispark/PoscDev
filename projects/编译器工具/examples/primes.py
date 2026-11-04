# 素数计算
def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i = i + 1
    return True

print('100以内的素数:')
for n in range(2, 100):
    if is_prime(n):
        print(n)