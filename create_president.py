from getpass import getpass
import bcrypt
from sqlalchemy import select
from database import SessionLocal
from models import workers

def main():
    name=input("nom: ")
    password = getpass("Password: ")          
    email = input("email : ")
    phone=input("phone number : ")
    with SessionLocal() as db:                
        exists = db.scalar(select(workers).where(workers.job == "president"))
        if exists:
            print("already exists")
            return
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        db.add(workers(name=name, hashed_pass=hashed, job="president" , email=email,phone_number=phone))
        db.commit()
        print("created")

if __name__ == "__main__":                    
    main()
