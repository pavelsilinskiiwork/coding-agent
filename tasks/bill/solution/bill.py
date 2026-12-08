def split_bill(total_cents, people):
    if people < 1:
        raise ValueError("people must be at least 1")
    share, extra = divmod(total_cents, people)
    return [share + 1] * extra + [share] * (people - extra)
