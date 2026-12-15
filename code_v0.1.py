import random
data_csv = []

num = random.randint(0,200)
tf = random.randint(0,1)
count = 0

while count < 10:
    data_csv.append(f'{num}, {num}, {tf}\n')
    count += 1

print(*data_csv)