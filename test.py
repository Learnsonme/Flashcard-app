from jose import jwt

SECRET = "The secret is hardwork"
Algorthim = "HS256"

token = jwt.encode({"user_id": 3}, SECRET,algorithm=Algorthim)
print(f"This is your {token} token")
decoded_token = jwt.decode(token,SECRET,algorithms=[Algorthim])
print(f"This is the decoded awnser {decoded_token}")