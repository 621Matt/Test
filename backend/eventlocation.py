# needs input validation 
# clean values of whitespace
# do perform geo search for values les than 3 or over 50
# exclude common vague terms like zoom, virtual, online, or location to be announced
# add UNC charlotte, Charlotte, NC to vague inputs like Student Union or Fretwell 100
# fix delay 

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
        query = address.strip()
        query += ', Charlotte, NC'
        location = geolocator.geocode(query)
        if location:
            return location.latitude, location.longitude
    except Exception as e:
        print(f"{e}")

    return None, None