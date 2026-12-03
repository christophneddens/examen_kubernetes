import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.engine import create_engine

# creating a FastAPI server
server = FastAPI(title='User API')

# creating a connection to the database
# The MySQL container runs in the same Pod as the API, so the API reaches it
# through localhost, written as its address 127.0.0.1 (with the name
# 'localhost' the MySQL client would look for a socket file instead,
# and that file only exists inside the MySQL container).
mysql_url = '127.0.0.1:3306'
mysql_user = 'root'
# The password is not hard-coded: Kubernetes gives it to the container as the
# environment variable MYSQL_ROOT_PASSWORD, taken from the Secret my-secret-eval.
mysql_password = os.environ.get('MYSQL_ROOT_PASSWORD')
database_name = 'Main'

# recreating the URL connection
connection_url = 'mysql://{user}:{password}@{url}/{database}'.format(
    user=mysql_user,
    password=mysql_password,
    url=mysql_url,
    database=database_name
)

# creating the connection
mysql_engine = create_engine(connection_url)


# creating a User class
class User(BaseModel):
    user_id: int = 0
    username: str = 'daniel'
    email: str = 'daniel@datascientest.com'


@server.get('/status')
async def get_status():
    """Returns 1
    """
    return 1


@server.get('/users')
async def get_users():
    with mysql_engine.connect() as connection:
        results = connection.execute('SELECT * FROM Users;')

    results = [
        User(
            user_id=i[0],
            username=i[1],
            email=i[2]
            ) for i in results.fetchall()]
    return results


@server.get('/users/{user_id:int}', response_model=User)
async def get_user(user_id):
    with mysql_engine.connect() as connection:
        results = connection.execute(
            'SELECT * FROM Users WHERE Users.id = {};'.format(user_id))

    results = [
        User(
            user_id=i[0],
            username=i[1],
            email=i[2]
            ) for i in results.fetchall()]

    if len(results) == 0:
        raise HTTPException(
            status_code=404,
            detail='Unknown User ID')
    else:
        return results[0]
