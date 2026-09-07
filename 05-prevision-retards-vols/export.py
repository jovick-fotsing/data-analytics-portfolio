from nycflights13 import flights
flights.to_csv("flights.csv", index=False)
print("flights.csv :", len(flights), "lignes")