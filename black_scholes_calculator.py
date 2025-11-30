import math
import scipy.stats as stats

try:
    while True:
        option_type = input("Enter option type ('call' or 'put'): ").strip().lower()
        if option_type in ['call', 'put']:
            break
        else:
            print("Invalid option type. Please enter 'call' or 'put'.")
    while True:
        S = float(input("Enter the current stock price (S): "))
        if S > 0:
            break
        else:
            raise ValueError("Stock price (S) must be positive.")
    while True:
        K = float(input("Enter the strike price (K): "))
        if K > 0:
            break
        else:
            raise ValueError("Strike price (K) must be positive.")
    r = 0.0439 
    while True:
        sigma = float(input("Enter the volatility (sigma, as decimal e.g., 0.2): "))
        if sigma > 0:
            break
        else:
            raise ValueError("Volatility (sigma) must be positive.")
    while True:
        T_t = float(input("Enter the time to expiration: "))/365
        if T_t > 0:
            break
        else:
            raise ValueError("Time to expiration (T - t) must be positive.")

    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T_t) / (sigma * math.sqrt(T_t))
    d2 = d1 - sigma * math.sqrt(T_t)

    call_price = S * stats.norm.cdf(d1) - K * math.exp(-r * T_t) * stats.norm.cdf(d2)

    put_price = K * math.exp(-r * T_t) * stats.norm.cdf(-d2) - S * stats.norm.cdf(-d1)

    if option_type == 'call':
        print(f"Call Option Price = {call_price:.4f}")
    else:
        print(f"Put Option Price = {put_price:.4f}")

except ValueError as e:
    print(f"Error: {e}")
except ZeroDivisionError:
    print("Error: Division by zero (check T_t or sigma).")
except Exception as e:
    print(f"An unexpected error occurred: {e}")