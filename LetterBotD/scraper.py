import requests
from bs4 import BeautifulSoup

def get_film_data(title):
    url = f"https://letterboxd.com/search/{title.replace(' ', '+')}/"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    film = soup.find('a', class_='film-title')
    if not film:
        return None
    film_url = f"https://letterboxd.com{film['href']}"
    film_page = requests.get(film_url)
    soup = BeautifulSoup(film_page.text, 'html.parser')
    return {
        'title': soup.find('h1', class_='headline-1').text,
        'synopsis': soup.find('div', class_='truncate').text.strip(),
        'poster': soup.find('img', class_='image')['src'],
        'rating': soup.find('meta', property='og:rating')['content'],
        'director': soup.find('span', class_='director').text.strip(),
        'url': film_url
    }

def get_user_data(username):
    url = f"https://letterboxd.com/{username}/"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    if not soup.find('h1', class_='profile-display-name'):
        return None
    return {
        'name': soup.find('h1', class_='profile-display-name').text,
        'bio': soup.find('div', class_='bio').text.strip() if soup.find('div', class_='bio') else "Sem bio"
    }