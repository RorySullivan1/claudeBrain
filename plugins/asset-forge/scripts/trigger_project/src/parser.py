def parse(line):
    tmp = line.strip().split(",")
    return {"id": tmp[0], "amount": float(tmp[1])}
