# -*- coding: utf-8 -*-
"""Generate a synthetic German used-car listings dataset (AutoScout-style schema)."""
import csv
import random

random.seed(3)
MAKES = {
    "BMW": ["3er", "5er", "X1", "X3"], "Audi": ["A3", "A4", "Q5", "A6"],
    "Mercedes-Benz": ["A-Klasse", "C-Klasse", "GLC", "E-Klasse"],
    "Volkswagen": ["Golf", "Passat", "Tiguan", "Polo"],
    "Opel": ["Corsa", "Astra", "Mokka"], "Skoda": ["Octavia", "Fabia", "Kodiaq"],
    "Ford": ["Focus", "Fiesta", "Kuga"],
}
FUEL = ["Benzin", "Diesel", "Hybrid", "Elektro"]
GEAR = ["Automatik", "Schaltgetriebe"]
CITIES = ["München", "Berlin", "Hamburg", "Köln", "Frankfurt", "Stuttgart", "Düsseldorf"]
BASE = {"BMW": 32000, "Audi": 31000, "Mercedes-Benz": 34000, "Volkswagen": 24000,
        "Opel": 17000, "Skoda": 20000, "Ford": 18000}

rows = []
for i in range(1, 4001):
    make = random.choice(list(MAKES))
    model = random.choice(MAKES[make])
    year = random.randint(2012, 2024)
    age = 2025 - year
    mileage = int(max(1000, random.gauss(age * 14000, 20000)))
    fuel = random.choices(FUEL, weights=[0.45, 0.33, 0.14, 0.08])[0]
    price = BASE[make] * (0.90 ** age) - mileage * 0.06
    price *= {"Benzin": 1.0, "Diesel": 1.03, "Hybrid": 1.12, "Elektro": 1.18}[fuel]
    price = int(max(1500, random.gauss(price, price * 0.10)))
    rows.append([i, make, model, year, mileage, price, fuel,
                 random.choice(GEAR), random.choice(CITIES)])

with open("data/cars.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["listing_id", "make", "model", "year", "mileage_km",
                "price_eur", "fuel_type", "gearbox", "city"])
    w.writerows(rows)
print(f"Wrote data/cars.csv ({len(rows)} listings)")
