import requests
from bs4 import BeautifulSoup
import tmdbsimple as tmdb
import random
import os
from dotenv import load_dotenv
import time

# Load TMDb API key
load_dotenv()
tmdb.API_KEY = os.getenv("TMDB_API_KEY")

class Letterboxd:
    def __init__(self):
        self.base_url = "https://letterboxd.com"
        self.tmdb_search = tmdb.Search()

    def get_movie_info(self, title):
        """Fetch movie details from TMDb for /filme"""
        try:
            response = self.tmdb_search.movie(query=title)
            if not response['results']:
                return None
            movie_id = response['results'][0]['id']
            movie = tmdb.Movies(movie_id)
            info = movie.info()
            credits = movie.credits()
            director = next((crew['name'] for crew in credits['crew'] if crew['job'] == 'Director'), 'N/A')
            return {
                'title': info['title'],
                'synopsis': info['overview'] or 'Sem sinopse disponível.',
                'poster': f"https://image.tmdb.org/t/p/w500{info['poster_path']}" if info['poster_path'] else None,
                'director': director,
                'rating': str(info['vote_average']),
                'url': f"https://www.themoviedb.org/movie/{movie_id}"
            }
        except:
            return None

    def get_user_review(self, user, film):
        """Scrape Letterboxd for a user's review of a film"""
        try:
            time.sleep(0.5)  # Avoid rate-limiting
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{user}/films/reviews/by/added/", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            film_div = soup.find("a", text=lambda t: film.lower() in t.lower() if t else False)
            if not film_div:
                return None
            review_url = self.base_url + film_div['href']
            review_page = requests.get(review_url, headers=headers)
            soup = BeautifulSoup(review_page.text, 'html.parser')
            review_text = soup.find("div", class_="body-text")
            rating = soup.find("span", class_="rating")
            return {
                'text': review_text.text.strip()[:500] + "..." if review_text else 'Sem texto.',
                'rating': rating['data-rating'] if rating else 'N/A',
                'url': review_url
            }
        except:
            return None

    def get_random_movie(self, genre=None, year=None):
        """Fetch a random movie from TMDb with optional filters"""
        try:
            params = {'sort_by': 'popularity.desc'}
            if year:
                params['primary_release_year'] = year
            if genre:
                genre_ids = {'action': 28, 'comedy': 35, 'drama': 18, 'horror': 27, 'sci-fi': 878}
                params['with_genres'] = genre_ids.get(genre.lower(), '')
            response = tmdb.Discover().movie(**params)
            if not response['results']:
                return None
            movie = random.choice(response['results'])
            movie_id = movie['id']
            movie = tmdb.Movies(movie_id)
            info = movie.info()
            return {
                'title': info['title'],
                'synopsis': info['overview'] or 'Sem sinopse disponível.',
                'poster': f"https://image.tmdb.org/t/p/w500{info['poster_path']}" if info['poster_path'] else None,
                'url': f"https://www.themoviedb.org/movie/{movie_id}"
            }
        except:
            return None

    def get_trailer_url(self, title):
        """Fetch trailer URL from TMDb"""
        try:
            response = self.tmdb_search.movie(query=title)
            if not response['results']:
                return None
            movie_id = response['results'][0]['id']
            movie = tmdb.Movies(movie_id)
            videos = movie.videos()
            for video in videos['results']:
                if video['type'] == 'Trailer' and video['site'] == 'YouTube':
                    return f"https://www.youtube.com/watch?v={video['key']}"
            return None
        except:
            return None

    def get_user_profile(self, name):
        """Scrape Letterboxd user profile"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{name}/", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            favorites = [f.find("img")['alt'] for f in soup.find_all("div", class_="film-poster")[:4] if f.find("img")]
            films_watched = soup.find("a", href=f"/{name}/films/")
            return {
                'url': f"{self.base_url}/{name}/",
                'favorites': favorites or ['N/A'],
                'films_watched': films_watched.text.split()[0] if films_watched else '0',
                'average_rating': 'N/A'  # Requires deeper scraping
            }
        except:
            return None

    def get_user_recent_films(self, name):
        """Fetch recent films from Letterboxd diary RSS"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{name}/films/diary/rss/", headers=headers)
            soup = BeautifulSoup(response.text, 'xml')
            items = soup.find_all("item")[:5]
            return [
                {'title': item.find("title").text.split(" - ")[0],
                 'rating': item.find("letterboxd:rating").text if item.find("letterboxd:rating") else 'N/A'}
                for item in items
            ]
        except:
            return None

    def get_user_favorites(self, name):
        """Scrape user's favorite films"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{name}/", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            favorites = soup.find_all("div", class_="film-poster")[:4]
            return [
                {'title': f.find("img")['alt'], 'url': self.base_url + f['data-film-link']}
                for f in favorites if f.find("img")
            ] or [{'title': 'N/A', 'url': ''}]
        except:
            return None

    def get_user_stats(self, name):
        """Scrape basic user stats"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{name}/films/", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            films_watched = soup.find("a", href=f"/{name}/films/")
            return {
                'films_watched': films_watched.text.split()[0] if films_watched else '0',
                'average_rating': 'N/A',
                'top_director': 'N/A',
                'top_actor': 'N/A'
            }
        except:
            return None

    def get_user_most_watched(self, name):
        """Placeholder for most-watched stats"""
        return {'director': 'N/A', 'actor': 'N/A', 'studio': 'N/A'}

    def get_user_watchlist(self, name):
        """Scrape user's watchlist"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"{self.base_url}/{name}/watchlist/", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            films = soup.find_all("div", class_="film-poster")[:5]
            return [
                {'title': f.find("img")['alt'], 'url': self.base_url + f['data-film-link']}
                for f in films if f.find("img")
            ] or [{'title': 'N/A', 'url': ''}]
        except:
            return None

    def get_trending_movies(self):
        """Fetch trending movies from TMDb"""
        try:
            response = tmdb.Trending().movie(period='week')
            return [
                {'title': movie['title'], 'rating': str(movie['vote_average']), 'url': f"https://www.themoviedb.org/movie/{movie['id']}"}
                for movie in response['results'][:10]
            ]
        except:
            return None

    def get_oscar_winners(self, year):
        """Scrape Wikipedia for Oscar winners"""
        try:
            time.sleep(0.5)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(f"https://en.wikipedia.org/wiki/{year}_Academy_Awards", headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            winners = {}
            for row in soup.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) > 1:
                    category = cells[0].text.strip()
                    winner = cells[1].text.strip()
                    if category and winner:
                        winners[category] = winner
            return winners or {'Best Picture': 'N/A'}
        except:
            return None