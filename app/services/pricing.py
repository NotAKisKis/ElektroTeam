def calculate_final_price(
    price_grosz: int, discount_type: str, discount_value: int
) -> int:
    """Calculate the final price in grosz, rounding half up."""
    if price_grosz < 0 or discount_value < 0:
        raise ValueError("Price and discount cannot be negative")
    if discount_type == "none" and discount_value == 0:
        return price_grosz
    if discount_type == "fixed" and discount_value <= price_grosz:
        return price_grosz - discount_value
    if discount_type == "percent" and discount_value <= 100:
        return (price_grosz * (100 - discount_value) + 50) // 100
    raise ValueError("Invalid discount")


def with_final_price(product: dict) -> dict:
    return {
        **product,
        "final_price_grosz": calculate_final_price(
            product["price_grosz"],
            product["discount_type"],
            product["discount_value"],
        ),
    }
