import numpy as np
import pandas as pd

df = pd.read_csv("./data/businesses.csv")

df = df[(df["type"] == "Restaurant") |
        (df["type"] == "Restaurant service rapide") |
        (df["type"] == "Casse-croûte")]

df = df[(df["statut"] == "Ouvert")]

boroughs = ["Ahuntsic-Cartierville", "Anjou", "Côte-des-Neiges-Notre-Dame-de-Grâce", "Lachine", "LaSalle", "Le Plateau-Mont-Royal", "Le Sud-Ouest", "L'Île-Bizard-Sainte-Geneviève", "Mercier-Hochelaga-Maisonneuve", "Montréal-Nord", "Outremont", "Pierrefonds-Roxboro", "Rivière-des-Prairies-Pointe-aux-Trembles", "Rosemont-La Petite-Patrie", "Saint-Laurent", "Saint-Leonard", "Verdun", "Ville-Marie", "Villeray-Saint-Michel-Parc-Extension", "Montreal"]
df = df[(df["city"].isin(boroughs))]

df = df.drop(columns=["state", "latitude", "longitude", "x", "y"])
df.to_csv("./data/filtered_restaurants.csv", sep=',', index=False)