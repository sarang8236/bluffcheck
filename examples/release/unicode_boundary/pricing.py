def शुल्क(राशि):
    match राशि:
        case 0:
            return "₹0"
        case _:
            return f"₹{राशि + 2}"
