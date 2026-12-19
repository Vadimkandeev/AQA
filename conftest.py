import requests
from constants.constants import BASE_URL, HEADERS, REGISTER_ENDPOINT, LOGIN_ENDPOINT, ADMIN_DATA, USER_ENDPOINT, LOGOUT_ENDPOINT,\
    MOVIES_ENDPOINT, REVIEW_ENDPOINT, BASE_API_URL, GENRES_ENDPOINT, location, price
import pytest
from utils.data_generator import DataGenerator
from random import randint
from api.api_manager import ApiManager
from resources.user_creds import SuperAdminCreds
from entities.user import User
from constants.roles import Roles


@pytest.fixture(scope="function")
def random_user_by_user():
    """
    Генерация случайного пользователя для тестов.
    """
    random_email = DataGenerator.generate_random_email()
    random_name = DataGenerator.generate_random_name()
    random_password = DataGenerator.generate_random_password()


    return {
        "email": random_email,
        "fullName": random_name,
        "password": random_password,
        "passwordRepeat": random_password,
        "roles": [Roles.USER.value]
    }

@pytest.fixture(scope = "function")
def random_user_by_admin():

    random_email = DataGenerator.generate_random_email()
    random_name = DataGenerator.generate_random_name()
    random_password = DataGenerator.generate_random_password()

    return {
        "email": random_email,
        "fullName": random_name,
        "password": random_password,
        "roles": [Roles.USER.value],
        "verified" : True,
        "banned" : False
    }


# Создаем нового пользователя от имени пользователя
@pytest.fixture(scope = "function")
def created_user_by_user(random_user_by_user):
    register_url = f"{BASE_URL}{REGISTER_ENDPOINT}"
    response = requests.post(register_url, json=random_user_by_user, headers=HEADERS)

    body = response.json()
    assert response.status_code == 201, "Ошибка регистрации пользователя"
    assert body['fullName'] == random_user_by_user['fullName']

    return body



# Создаем нового пользователя от имени админа
@pytest.fixture(scope = "function")
def created_user_by_admin(random_user_by_admin, auth_admin_headers):
    register_url = f"{BASE_URL}{USER_ENDPOINT}"
    response = requests.post(register_url, json=random_user_by_admin, headers=auth_admin_headers)
    body = response.json()
    assert response.status_code == 201, "Ошибка регистрации пользователя"
    assert body['fullName'] == random_user_by_admin['fullName']

    return body


# Логинимся для получения токена ПОЛЬЗОВАТЕЛЯ (аутентификация)
@pytest.fixture(scope="function")
def user_tokens(random_user_by_user, created_user_by_user):
    login_url = f"{BASE_URL}{LOGIN_ENDPOINT}"
    user_data = random_user_by_user
    login_data = {
        "email": user_data["email"],
        "password": user_data["password"]
    }

    response = requests.post(login_url, json=login_data, headers=HEADERS)

    # Получаем токен
    data = response.json()
    assert data.get("accessToken"), "accessToken отсутствует в ответе"
    assert data.get("refreshToken"), "refreshToken отсутствует в ответе"
    token = {"accessToken": data.get("accessToken"), "refreshToken": data.get("refreshToken")}
    return token



# Логинимся для получения токена АДМИНА
@pytest.fixture(scope="class")
def admin_tokens():
    login_url = f"{BASE_URL}{LOGIN_ENDPOINT}"
    login_data = ADMIN_DATA
    response = requests.post(login_url, json=login_data, headers=HEADERS)
    assert response.status_code == 200, "Ошибка авторизации"

    # Получаем токен
    data = response.json()
    assert data.get("accessToken"), "accessToken отсутствует в ответе"
    token = {"accessToken": data.get("accessToken")}
    return token



# Подготавливаем заголовок для АДМИНА с токеном
@pytest.fixture(scope="class")
def auth_admin_headers(admin_tokens):
    return {
        **HEADERS,
        "Authorization": f"Bearer {admin_tokens['accessToken']}"
    }



# Подготавливаем заголовок для ЮЗЕРА с токеном
@pytest.fixture(scope="function")
def auth_user_headers(user_tokens):
    return {
        **HEADERS,
        "Authorization": f"Bearer {user_tokens['accessToken']}"
    }

def build_refresh_cookies(tokens):
    return {
        "refresh_token": tokens["refreshToken"]
    }

# Получаем куки для АДМИНА
@pytest.fixture
def admin_refresh_cookies(admin_tokens):
    return build_refresh_cookies(admin_tokens)

# Получаем куки для ПОЛЬЗОВАТЕЛЯ
@pytest.fixture
def user_refresh_cookies(user_tokens):
    return build_refresh_cookies(user_tokens)


# Проводим разлогин для негативной проверки Обновления токена
@pytest.fixture(scope="session")
def logout_user(user_tokens):
    logout_url = f"{BASE_URL}{LOGOUT_ENDPOINT}"
    response = requests.get(logout_url, headers=HEADERS)
    assert response.status_code == 200, "Ошибка выхода из учетной записи"



# Создаем тело запроса для создания киноафиши
@pytest.fixture(scope = "function")
def created_data_movie(created_random_genre):
    genre_id = created_random_genre["id"]
    movie_name = DataGenerator.generate_random_movie_name()
    movie_description = DataGenerator.generate_random_movie_description()
    body = {
      "name": movie_name,
      "imageUrl": "https://example.com/image.png",
      "price": 12,
      "description": movie_description,
      "location": "SPB",
      "published": True,
      "genreId": genre_id
    }
    return body


#Создание афиши
@pytest.fixture(scope = "function")
def created_movie(created_data_movie, auth_admin_headers):
    create_movie_url = f"{BASE_API_URL}{MOVIES_ENDPOINT}"

    body = created_data_movie

    response = requests.post(create_movie_url, json=body, headers=auth_admin_headers)

    # Проверки
    assert response.status_code == 201, "Ошибка создания афиши"
    response_data = response.json()
    return response_data

#Создание уникальных жанров
@pytest.fixture(scope="class")
def created_group_genres(super_admin, auth_admin_headers):
    unique_suffix = randint(1000, 9999)
    genres_id=[]
    req_body={}
    genre = [f"drama_{unique_suffix}", f"comedy_{unique_suffix}", f"fantasy_{unique_suffix}", f"action_{unique_suffix}"]
    try:
        for genre_name in genre:
            req_body["name"] = genre_name
            response = super_admin.api.genres_api.created_genres(req_body)
            body = response.json()
            genres_id.append(body["id"])

        yield genres_id
    finally:
        failed_deletions = []
        for genre_id in genres_id:
            try:
                response = requests.delete(f"{BASE_API_URL}{GENRES_ENDPOINT}/{genre_id}", headers=auth_admin_headers)
                if response.status_code != 200:
                    failed_deletions.append(genre_id)
            except requests.exceptions.RequestException:
                failed_deletions.append(genre_id)
                print("Ошибка удаления жанра")
        assert len(failed_deletions) == 0, f"Тестовые данные удалены не полностью {failed_deletions}"
# ОСТАНОВИЛСЯ НА ЭТОМ МОМЕНТЕ---------------------------------------------------------------------------------


#**************************************************************************
#Фабрика для многократного создания данных для афиш с заданными параметрами
@pytest.fixture(scope="class")
def movie_factory():
    def created_data_movie(genre_id, price, location):
        movie_name = DataGenerator.generate_random_movie_name()
        movie_description = DataGenerator.generate_random_movie_description()
        body = {
            "name": movie_name,
            "imageUrl": "https://example.com/image.png",
            "price": price,
            "description": movie_description,
            "location": location,
            "published": True,
            "genreId": genre_id
        }
        return body
    return created_data_movie


#Фикстура для создания группы афиш
@pytest.fixture(scope="class")
def created_movies(created_group_genres, movie_factory, auth_admin_headers):
    create_movie_url = f"{BASE_API_URL}{MOVIES_ENDPOINT}"
    movies_id= []
    try:
        for genre in created_group_genres:
            for j in range(2):
                for i in range(4):
                    body = movie_factory(genre, price[i], location[j])
                    response = requests.post(create_movie_url, json=body, headers=auth_admin_headers)
                    # Проверка получения статус-кода. Ожидается 201
                    assert response.status_code == 201, "Ошибка создания афиши"
                    movies_id.append(response.json()["id"]) # Записываю id афиши в список

        yield
    finally:
        failed_deletions = []
        for movie_id in movies_id:
            try:
                response = requests.delete(f"{BASE_API_URL}{MOVIES_ENDPOINT}/{movie_id}", headers=auth_admin_headers)
                if response.status_code != 200:
                    failed_deletions.append(movie_id)
            except requests.exceptions.RequestException:
                failed_deletions.append(movie_id)
                print("Ошибка удаления афиши")
        assert len(failed_deletions) == 0, f"Тестовые данные удалены не полностью {failed_deletions}"







# Удаление афиши
@pytest.fixture(scope = "function")
def delete_movie(auth_admin_headers, created_movie):
    movie = created_movie
    movie_id = movie["id"]

    delete_movie_url = f"{BASE_API_URL}{MOVIES_ENDPOINT}/{movie_id}"

    response = requests.delete(delete_movie_url, headers=auth_admin_headers)

    # Логируем ответ для диагностики
    print(f"Response status: {response.status_code}")
    print(f"Response body: {response.text}")

    # Проверка получения статус-кода. Ожидается 200
    assert response.status_code == 200, "Ошибка удаления афиши"


# Создаем строку параметров для запроса списка афиш
@pytest.fixture(scope = "function")
def created_params_for_get_list():
    params = f"?pageSize={randint(1, 10)}&page={randint(1, 5)}&minPrice={randint(1, 2)}\
    &maxPrice={randint(20, 1000)}&locations=MSK&locations=SPB&published=true&genreId=1&createdAt=asc"
    return params


# Создаем отзыв о фильме
@pytest.fixture(scope = "function")
def created_new_review(auth_admin_headers, created_movie):

    response_body = created_movie

    movie_id = response_body["id"]

    body = DataGenerator.created_body_for_review()

    url_create_review = f"{BASE_API_URL}{MOVIES_ENDPOINT}/{movie_id}{REVIEW_ENDPOINT}"

    response = requests.post(url_create_review, json=body, headers=auth_admin_headers)
    # Проверки
    assert response.status_code == 201, "Ошибка создания отзыва"
    return response.json()



# Cоздаём сессии
@pytest.fixture(scope="session")
def session_factory():
    def create_session(tokens):
        session = requests.Session()
        session.headers.update(HEADERS)
        session.headers.update({"Authorization": f"Bearer {tokens['accessToken']}"})
        return session
    return create_session


# Сессия без авторизации. Для публичных АПИ
@pytest.fixture(scope="session")
def unauth_session():
    session = requests.Session()
    session.headers.update(HEADERS)
    return session

@pytest.fixture(scope="session")
def session():
    """
    Фикстура для HTTP сессии.
    """
    http_session = requests.Session()
    yield http_session
    http_session.close()


@pytest.fixture(scope="session")
def api_manager(session):
    """
    Фикстура для создания экземпляра ApiManager
    """
    return ApiManager(session)


@pytest.fixture(scope="function")
def generate_genre_data():
    genre = {"name": DataGenerator.generate_genre()}
    return genre


#++++++++++++++++++++++++++++++++++++++++++
@pytest.fixture(scope="function")
def created_random_genre(generate_genre_data, super_admin):
    #body = generate_genre_data
    #url_created_genre = f"{BASE_API_URL}{GENRES_ENDPOINT}"
    response = super_admin.api.genres_api.created_genres(generate_genre_data)

    return response.json()


# Создаем данные для платежа
@pytest.fixture(scope="function")
def created_payment_data(created_movie):
    generator_data = DataGenerator.created_card_data()
# Не принимает номер карты. Решить, какой номер карты передавать
#----------------------------------------------------
    data = {
        "movieId": created_movie["id"],
        "amount": randint(1, 5),
        "card": {
            "cardNumber": "1234567890123456",
            "cardHolder": DataGenerator.generate_random_name(),
            "expirationDate": generator_data["expiration_date"],
            "securityCode":  generator_data["security_code"]
        }
    }

    return data



@pytest.fixture(scope="class")
def user_session():
    user_pool = []

    def _create_user_session():
        session = requests.Session()
        user_session = ApiManager(session)
        user_pool.append(user_session)
        return user_session

    yield _create_user_session

    for user in user_pool:
        user.close_session()


@pytest.fixture(scope="class")
def super_admin(user_session):
    new_session = user_session()

    super_admin = User(
        SuperAdminCreds.USERNAME,
        SuperAdminCreds.PASSWORD,
        [Roles.SUPER_ADMIN.value],
        new_session
    )

    super_admin.api.auth_api.authenticate(super_admin.creds)
    return super_admin


@pytest.fixture
def common_user(user_session, super_admin, random_user_by_admin):
    new_session = user_session()

    common_user = User(
        random_user_by_admin['email'],
        random_user_by_admin['password'],
        [Roles.USER.value],
        new_session
    )
    super_admin.api.user_api.create_user(random_user_by_admin)
    common_user.api.auth_api.authenticate(common_user.creds)
    return common_user



@pytest.fixture
def admin(user_session):
    new_session = user_session()

    admin = User(
        SuperAdminCreds.USERNAME,
        SuperAdminCreds.PASSWORD,
        [Roles.ADMIN.value],
        new_session
    )

    admin.api.auth_api.authenticate(admin.creds)
    return admin
