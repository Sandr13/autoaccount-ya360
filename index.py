import os
import json
import random
import string
import requests
import urllib.parse
import base64

PACHCA_API_TOKEN = os.environ.get('PACHCA_API_TOKEN')
PACHCA_CHAT_ID = os.environ.get('PACHCA_CHAT_ID')
SECRET_KEY = os.environ.get('SECRET_KEY')  # Проверка заголовка X-Secret

def send_to_pachka(message):
    url = 'https://api.pachca.com/api/shared/v1/messages/'
    headers = {
        'Authorization': f'Bearer {PACHCA_API_TOKEN}',
        'Content-Type': 'application/json'
    }
    payload = {
        "message": {
            "entity_type": "discussion",
            "entity_id": PACHCA_CHAT_ID,
            "content": message
        }
    }
    response = requests.post(url, headers=headers, json=payload)
    return response

def transliterate_ru_to_en(text):
    mapping = {
        'а':'a', 'б':'b', 'в':'v', 'г':'g', 'д':'d', 'е':'e', 'ё':'e', 'ж':'zh', 'з':'z',
        'и':'i', 'й':'i', 'к':'k', 'л':'l', 'м':'m', 'н':'n', 'о':'o', 'п':'p', 'р':'r',
        'с':'s', 'т':'t', 'у':'u', 'ф':'f', 'х':'kh', 'ц':'ts', 'ч':'ch', 'ш':'sh', 'щ':'shch',
        'ы':'y', 'э':'e', 'ю':'yu', 'я':'ya', 'ь':'', 'ъ':''
    }
    result = ''
    for ch in text.lower():
        result += mapping.get(ch, ch)
    return result

def generate_login(last_name, first_name):
    first_letter = transliterate_ru_to_en(first_name[0].lower())
    translit_last_name = transliterate_ru_to_en(last_name.lower())
    login = f"{first_letter}.{translit_last_name}@bnovo.ru"
    return login

def generate_password(length=12):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

MALE_NAMES = {
    'александр', 'михаил', 'никита', 'данила', 'даниил', 'максим', 'арсений', 'иван', 'вячеслав',
    'павел', 'николай', 'владимир', 'константин', 'евгений', 'сергей', 'андрей', 'владислав',
    'юрий', 'роман', 'игорь', 'артём', 'дмитрий', 'виталий', 'алексей', 'ярослав', 'илья',
    'борис', 'антон', 'денис', 'валерий', 'степан', 'валентин', 'григорий', 'станислав'
}

FEMALE_NAMES = {
    'алёна', 'алина', 'анастасия', 'анна', 'варвара', 'вера', 'виктория', 'влада',
    'галина', 'евгения', 'елена', 'ельвира', 'ирина', 'ксения', 'любовь', 'марина',
    'марианна', 'мария', 'наталья', 'оксана', 'ольга', 'светлана', 'софия', 'таисия',
    'татьяна', 'юлия', 'яна', 'александра', 'лилия', 'людмила', 'карина', 'инна',
    'нина', 'полина', 'екатерина', 'дарья', 'антонина', 'валерия', 'арина', 'надежда'
}

def determine_gender(name):
    name = name.lower()
    if name in MALE_NAMES:
        return 'male'
    if name in FEMALE_NAMES:
        return 'female'
    return None

def extract_lastname_firstname(full_title):
    words = full_title.strip().split()
    if len(words) < 3:
        return None, None
    last_three = words[-3:]
    return last_three[0], last_three[1]

def parse_body(event):
    body = event.get("body")
    if event.get("isBase64Encoded"):
        try:
            body = base64.b64decode(body).decode("utf-8")
        except Exception as e:
            print("Ошибка при декодировании base64:", str(e))
            return {}
    if not body:
        return {}
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return dict(urllib.parse.parse_qsl(body))

def get_departments_mapping():
    url = "https://api360.yandex.net/directory/v1/org/8059435/departments"
    headers = {
	"Authorization": f"OAuth {os.environ['YA360_OAUTH_TOKEN']}",
        "X-Org-ID": "8059435"
    }

    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Ошибка при получении отделов: {response.status_code}, {response.text}")

    data = response.json()
    departments = data.get("departments", [])
    return {dept["name"]: dept["id"] for dept in departments}

def create_yandex_user(last_name, first_name, login, password, gender, department_id):
    url = f"https://api360.yandex.net/directory/v1/org/{os.environ['YA360_ORG_ID']}/users"
    headers = {
        "Authorization": f"OAuth {os.environ['YA360_OAUTH_TOKEN']}",
        "X-Org-ID": os.environ['YA360_ORG_ID'],
        "Content-Type": "application/json"
    }

    user_payload = {
        "name": {
            "first": first_name,
            "last": last_name
        },
        "nickname": login.split('@')[0],  # логин без домена
        "gender": gender,
        "departmentId": department_id,
        "password": password
    }

    response = requests.post(url, headers=headers, json=user_payload)
    print("Ответ API360:", response.status_code, response.text)
    if response.status_code != 200:
        raise Exception(f"Ошибка при создании пользователя: {response.status_code}, {response.text}")

    return response.json()

DEPARTMENT_TAGS = {
    "Отдел маркетинга": "Маркетинг",
    "Отдел поддержки": "Поддержка",
    "Отдел продаж": "Продажи",
    "Отдел продукта": "Продукт",
    "Финансовый отдел": "Финансы",
    "HR": "HR",
    "Юридический отдел": "Юристы",
    "Отдел разработки": "Разработка",
    "Административный отдел": "Административный",
    "Отдел сопровождения клиентов": "Сопровождение",
    "Отдел развития": "Развитие",
    "КДП": "КДП",
    "Отдел аналитики": "Разработка",
    "Отдел гибких бизнес-практик": "Разработка",
    "Smartway": "Руководители",
    "Отдел контроля качества": "Контроль качества",
    "Отдел информационной инфраструктуры": "ИТ",
}

def create_pachka_user(first_name, last_name, nickname, email, department, format_raboty):
    # Подбор тегов
    tags = []
    if format_raboty == "Офисный":
        tags.append("Офис")
    department_tag = DEPARTMENT_TAGS.get(department)
    if department_tag:
        tags.append(department_tag)
    
    # Формирование тела запроса
    payload = {
        "user": {
            "first_name": first_name,
            "last_name": last_name,
            "nickname": nickname,
            "email": email,
            "department": department,
            "role": "user",
            "suspended": False,
            "list_tags": tags,
            "bot": False,
            "time_zone": "Europe/Moscow",
            "skip_email_notify": True
        }
    }

    headers = {
        "Authorization": f"Bearer {os.environ['PACHCA_CREATION_TOKEN']}",
        "Content-Type": "application/json"
    }

    response = requests.post(
        "https://api.pachca.com/api/shared/v1/users",
        json=payload,
        headers=headers
    )
    
    if response.status_code == 201:
        return {"status": "success", "data": response.json()}
    else:
        return {"status": "error", "code": response.status_code, "details": response.text}

def add_tracker_comment(issue_id, text):
    url = f"https://api.tracker.yandex.net/v2/issues/{issue_id}/comments"
    
    headers = {
        "Authorization": f"OAuth {os.environ['TRACKER_OAUTH_TOKEN']}",
        "X-Org-ID": os.environ['TRACKER_ORG_ID'],
        "Content-Type": "application/json"
    }

    payload = {"text": text}

    response = requests.post(url, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()


def handler(event, context):
    try:
        print("Получен event:", json.dumps(event))
        headers = event.get('headers', {})
        if headers.get('X-Secret') != SECRET_KEY:
            print("Неверный секретный ключ")
            return {
                "statusCode": 403,
                "body": "Недопустимый секретный ключ"
            }

        body = parse_body(event)
        print("Разобранное тело запроса:", body)

        full_name = body.get("full_name")
        department = body.get("department")
        format_raboty = body.get("formatRaboty")
        issueKey = body.get("issueKey")

        if not full_name or not department or not format_raboty or not issueKey:
            print("Отсутствует full_name, department, format_raboty или issueKey")
            return {
                "statusCode": 400,
                "body": "Не указаны обязательные поля full_name, department, format_raboty или issueKey"
            }

        last_name, first_name = extract_lastname_firstname(full_name)
        print("Извлечены Фамилия и Имя:", last_name, first_name)

        departments_map = get_departments_mapping()
        department_id = departments_map.get(department)
        if not department_id:
            print("Не найден departmentID по названию:", department)
            return {
                "statusCode": 400,
                "body": f"Не удалось найти ID для отдела: {department}"
            }
        print("Получен department_id:", department_id)

        if not last_name or not first_name:
            return {
                "statusCode": 400,
                "body": "Не удалось извлечь Фамилию и Имя из full_name"
            }

        login = generate_login(last_name, first_name)
        password = generate_password()
        gender = determine_gender(first_name)

        print("Сгенерированные данные:", login, gender)

        create_yandex_user(last_name, first_name, login, password, gender, department_id)

        message = (
            f"Учетная запись успешно создана в Яндекс 360:\n"
            f"{last_name} {first_name}\n"
            f"Отдел: {department} (ID: {department_id})\n"
            f"Логин: {login}\n"
            f"Пароль: {password}\n"
            f"Пол: {gender}"
        )

        resp = send_to_pachka(message)
        print("Ответ Пачки:", resp.status_code, resp.text)

        if not (200 <= resp.status_code < 300):
            return {
                "statusCode": 500,
                "body": f"Ошибка при отправке в Пачку: {resp.status_code} {resp.text}"
            }

        nickname = login.split('@')[0] # логин без домена

        create_pachka_user(
            first_name = first_name,
            last_name = last_name,
            nickname = nickname,
            email = login,
            department = department,
            format_raboty = format_raboty
        )

        message2 = (
            f"Учетная запись {last_name} {first_name} (@{nickname}) успешно создана в Пачке."
        )

        resp2 = send_to_pachka(message2)
        print("Ответ Пачки #2:", resp2.status_code, resp2.text)

        if not (200 <= resp2.status_code < 300):
            return {
                "statusCode": 500,
                "body": f"Ошибка при отправке в Пачку #2: {resp2.status_code} {resp2.text}"
            }
        
        resp3 = add_tracker_comment(issueKey, login)
        print("Ответ Трекера:", resp3)

        return {
            "statusCode": 200,
            "body": f"Сообщения успешно отправлены: {last_name} {first_name} ({department})"
        }

    except Exception as e:
        print("Исключение:", str(e))
        msg = (
            f"❌Ошибка: {str(e)}\n"
            f"{last_name} {first_name}\n"
            f"Отдел: {department} (ID: {department_id})\n"
            f"Логин: {login}\n"
        )
        send_to_pachka(msg)
        return {
            "statusCode": 500,
            "body": f"Исключение в функции: {str(e)}"
        }