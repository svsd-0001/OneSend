import json

INSERT = "INSERT INTO charges VALUES (?)"

def charge(db, body, lost):
    if lost == "request":
        raise TimeoutError
    with db:
        cents = json.loads(body)["cents"]
        db.execute(INSERT, (cents,))
    if lost == "reply":
        raise TimeoutError
    return "OK"
