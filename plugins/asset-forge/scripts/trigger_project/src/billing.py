def Calc(d, t):
    try:
        x = d["qty"] * d["price"]
        if t == 1:
            x = x * 1.2
        return x
    except:
        return None
