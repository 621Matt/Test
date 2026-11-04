# needs input validation 
# clean values of whitespace
# do perform geo search for values les than 3 or over 50
# exclude common vague terms like zoom, virtual, online, or location to be announced
# add UNC charlotte, Charlotte, NC to vague inputs like Student Union or Fretwell 100
# fix delay 

# delay can be fixed with geopy rate limiter
# improve address locator

from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="NinerAtlas (atlas@gmail.com)")

def getCoordinates(address):
    if not address:
        return None, None

    cleanedAddress = address.strip().lower()
    excludedVals = ["zoom", "virtual", "online", "location to be announced"]
    if any(exc in cleanedAddress for exc in excludedVals):
        return None, None
    
    try:
        # Will need to add more shorthands aliases when needed
        # 
        building_aliases = {
            "mebane": "Mebane Hall",
            "atkins": "Atkins Library",
            "cone": "Cone University Center",
            "colvard": "Colvard Building"
        }

        if cleanedAddress in building_aliases:
            query = building_aliases[cleanedAddress]
        # else:
        #     query = f"{address}, The University of North Carolina at Charlotte"
        location = geolocator.geocode(query)
        if location:
            return location.latitude, location.longitude
    except Exception as e:
        print(f"{e}")

    return None, None