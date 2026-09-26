import pandas as pd
def sample_restaurant(df):
    city = df["city"].dropna().sample(1).iloc[0]
    restaurants = df[df["city"] == city]
    return city, restaurants.sample(1).iloc[0]