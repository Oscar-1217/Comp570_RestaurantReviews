import sys
import pandas as pd
from src.sample import sample_restaurant

def main(args):
    df = pd.read_csv(args[1])
    n = int(args[2])

    for _ in range(n):
        city, restaurant = sample_restaurant(df)
        print(f"{city}, {restaurant["name"]}, {restaurant["address"]}")

if __name__ == "__main__":
    main(sys.argv)