import math
from scipy.stats import norm

def black_scholes_price_and_rho(S, K, T, r, sigma, option_type):
    """
    Calculate Black-Scholes option price and Rho for reference.
    """
    try:
        d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        
        if option_type.lower() == 'call':
            price = S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
            rho = K * T * math.exp(-r * T) * norm.cdf(d2)
        elif option_type.lower() == 'put':
            price = K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
            rho = -K * T * math.exp(-r * T) * norm.cdf(-d2)
        else:
            raise ValueError("Option type must be 'call' or 'put'.")
        return round(price, 4), round(rho / 100, 4)  # Rho scaled per 1% change
    except Exception as e:
        print(f"Error in Black-Scholes calculation: {e}")
        return None, None

def estimate_price_change(reference_price, delta, gamma, theta, vega, rho, dS=0, dt=0, dsigma=0, dr=0):
    """
    Estimate option price change using Greeks.
    
    Parameters:
    - reference_price: Starting option price
    - delta, gamma, theta, vega: Greeks (rho can be None or 0)
    - dS: Change in underlying price
    - dt: Change in time (in years)
    - dsigma: Change in implied volatility (e.g., 0.01 for 1%)
    - dr: Change in interest rate (e.g., 0.01 for 1%)
    
    Returns:
    New estimated price or None if invalid
    """
    if reference_price is None or any(g is None for g in [delta, gamma, theta, vega]):
        return None
    rho = rho if rho is not None else 0  # Use 0 if Rho not provided
    try:
        price_change = (delta * dS) + (0.5 * gamma * dS**2) + (theta * dt) + (vega * dsigma) + (rho * dr)
        return round(reference_price + price_change, 4)
    except Exception as e:
        print(f"Error in price estimation: {e}")
        return None

def get_float_input(prompt, allow_empty=True):
    """Helper function to get valid float input or None."""
    while True:
        try:
            value = input(prompt).strip()
            if allow_empty and value == "":
                return None
            return float(value)
        except ValueError:
            print("Please enter a valid number or press Enter for default (None).")

def get_option_type():
    """Helper function to get valid option type."""
    while True:
        value = input("Enter option type ('call' or 'put'): ").strip().lower()
        if value in ['call', 'put']:
            return value
        print("Invalid option type. Please enter 'call' or 'put'.")

def main():
    print("Option Price Calculator Using Greeks (Rho Optional)")
    print("Enter Greeks (Delta, Gamma, Theta, Vega) and market inputs.")
    print("Rho is optional (leave blank if not provided).")
    print("Press Ctrl+C to exit.")
    
    while True:
        try:
            # Get market inputs
            S = get_float_input("Enter current underlying price (S): ")
            K = get_float_input("Enter strike price (K): ")
            T = get_float_input("Enter time to expiration in days: ")/365.0
            r = get_float_input("Enter risk-free interest rate (r, e.g., 0.05): ")
            sigma = get_float_input("Enter implied volatility (sigma, e.g., 0.25): ")
            option_type = get_option_type()
            
            # Get Greeks
            delta = get_float_input("Enter Delta (e.g., 0.6 for calls, -0.4 for puts): ")
            gamma = get_float_input("Enter Gamma (e.g., 0.02): ")
            theta = get_float_input("Enter Theta (annual, e.g., -10.0): ")
            vega = get_float_input("Enter Vega (per 1% volatility change, e.g., 0.25): ")
            rho = get_float_input("Enter Rho (per 1% rate change, e.g., 0.1, or leave blank): ", allow_empty=True)
            
            # Get reference price
            reference_price = get_float_input("Enter reference option price (or leave blank to compute): ", allow_empty=True)
            
            # Get changes for estimation
            dS = get_float_input("Enter change in underlying price (dS, e.g., 1 for $1 increase): ", allow_empty=True) or 0
            dt = get_float_input("Enter change in time (dt in years, e.g., 0.00274 for 1 day): ", allow_empty=True) or 0
            dsigma = get_float_input("Enter change in implied volatility (dsigma, e.g., 0.01 for 1%): ", allow_empty=True) or 0
            dr = get_float_input("Enter change in interest rate (dr, e.g., 0.01 for 1%): ", allow_empty=True) or 0
            
            # Compute Black-Scholes price and Rho if all inputs provided
            bs_price, calculated_rho = None, None
            if all(x is not None for x in [S, K, T, r, sigma]):
                if T > 0 and sigma > 0:
                    bs_price, calculated_rho = black_scholes_price_and_rho(S, K, T, r, sigma, option_type)
            
            # Use calculated Rho if user didn't provide one and dr != 0
            rho_to_use = rho if rho is not None else (calculated_rho if calculated_rho is not None and dr != 0 else 0)
            
            # Estimate price using Greeks if reference price and required Greeks provided
            estimated_price = None
            if reference_price is not None and all(g is not None for g in [delta, gamma, theta, vega]):
                estimated_price = estimate_price_change(reference_price, delta, gamma, theta, vega, rho_to_use, dS, dt, dsigma, dr)
            
            # Display results
            print("\nResults:")
            if bs_price is not None:
                print(f"Black-Scholes Price: {bs_price}")
                if calculated_rho is not None:
                    print(f"Calculated Rho: {calculated_rho}")
            else:
                print("Black-Scholes Price: Not calculated (missing or invalid inputs)")
            if estimated_price is not None:
                print(f"Estimated Price (using Greeks): {estimated_price}")
            else:
                print("Estimated Price: Not calculated (missing reference price or required Greeks)")
            
            # Ask to calculate again
            again = input("\nCalculate another price? (y/n): ").strip().lower()
            if again != 'y':
                print("Exiting calculator.")
                break
        except KeyboardInterrupt:
            print("\nExiting calculator.")
            break
        except Exception as e:
            print(f"Error: {e}")
            print("Please try again.")

if __name__ == "__main__":
    main()