# needs input validation 
# clean values of whitespace
# do perform geo search for values les than 3 or over 50
# exclude common vague terms like zoom, virtual, online, or location to be announced
# add UNC charlotte, Charlotte, NC to vague inputs like Student Union or Fretwell 100
# fix delay 

# delay can be fixed with geopy rate limiter
# improve address locator
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geolocator = Nominatim(user_agent="NinerAtlas (atlas@gmail.com)")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.0)

def getCoordinates(address):
    if not address:
        return None, None

    cleanedAddress = address.strip().lower()
    excludedVals = ["zoom", "virtual", "online", "location to be announced"]
    if any(exc in cleanedAddress for exc in excludedVals):
        return None, None
    
    try:
        # Will need to add more shorthands aliases when needed
        building_aliases = {
            "mebane": "Mebane Hall",
            "chhs" : "College of Health and Human Services",
            "atkins": "Atkins Library",
            "cone": "Cone University Center",
            "colvard": "Colvard Building",
            "woodward": "Woodward Hall"
        }

        building = next(
            (
                name
                for alias, name in building_aliases.items()
                if alias in cleanedAddress
            ),
            None
        )

        if building:
            query = f"{building}, UNC Charlotte, Charlotte, NC"
        else:
            query = f"{address.strip()}, Charlotte, NC"


        location = geocode(query)
        if location:
            return location.latitude, location.longitude
    except Exception as e:
        print(f"{e}")

    return None, None