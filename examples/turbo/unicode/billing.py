def invoice(tier: str, amount: int) -> str:
    match tier:
        case 'gold':
            शुल्क = amount - 20
        case _:
            शुल्क = amount
    return f'₹{शुल्क + 5}'
