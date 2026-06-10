import random
import math

def generate_custom_random():
    # 할인 가격
    X = [5555, 11111, 22222, 55555]
    
    # 할인 가격 중 하나(x)를 무작위로 선택
    x = random.choice(X)
    
    # 난수 범위 설정
    min_val = 10_000_000
    max_val = 90_000_000
    
    # 난수 선택
    random_number = random.randint(min_val, max_val)
    checksum = sum(map(int, str(random_number)))
    
    # 할인 번호 생성
    result = random_number + x
    
    return random_number, result, checksum

original_number, sale_code, checksum = generate_custom_random()

code_front = math.floor(sale_code/10000)

print(f"무작위 값: {original_number}, 체크섬: {checksum*87}, \
할인 번호: {code_front} {sale_code - code_front*10000} {checksum*87}")
