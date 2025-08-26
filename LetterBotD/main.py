import discord
from discord import app_commands
from discord.ext import tasks
from letterboxd import Letterboxd
from database import Database
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

class Letterbotd(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        self.letterboxd = Letterboxd()
        self.db = Database()

    async def setup_hook(self):
        await self.tree.sync()

    # Background task for notifications
    @tasks.loop(minutes=10)
    async def check_notifications(self):
        for guild in self.guilds:
            for discord_id, letterboxd_user in self.db.get_notifications(guild.id):
                recent_films = self.letterboxd.get_user_recent_films(letterboxd_user)
                if recent_films:
                    user = self.get_user(int(discord_id))
                    channel = guild.system_channel or (await guild.fetch_channels())[0]
                    await channel.send(f"{user.mention}, {letterboxd_user} logged {recent_films[0]['title']}!")

client = Letterbotd()

@client.event
async def on_ready():
    print(f'Logged in as {client.user}')
    client.check_notifications.start()

# /filme [title] - Movie details from TMDb
@client.tree.command(name="filme", description="Mostra informações de um filme")
@app_commands.describe(title="Título do filme")
async def filme(interaction: discord.Interaction, title: str):
    await interaction.response.defer()  # Defer response to avoid timeout
    movie = client.letterboxd.get_movie_info(title)
    if movie:
        embed = discord.Embed(title=movie['title'], description=movie['synopsis'], url=movie['url'])
        if movie['poster']:
            embed.set_image(url=movie['poster'])
        embed.add_field(name="Diretor", value=movie['director'], inline=True)
        embed.add_field(name="Nota Média", value=movie['rating'], inline=True)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Filme não encontrado.")

# /review [user] [film] - Scrape user review from Letterboxd
@client.tree.command(name="review", description="Puxa a última review de um usuário para um filme")
@app_commands.describe(user="Nome de usuário no Letterboxd", film="Título do filme")
async def review(interaction: discord.Interaction, user: str, film: str):
    await interaction.response.defer()
    review = client.letterboxd.get_user_review(user, film)
    if review:
        embed = discord.Embed(title=f"Review de {user} para {film}", description=review['text'], url=review['url'])
        embed.add_field(name="Nota", value=review['rating'], inline=True)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Review não encontrada.")

# /random - Random movie from TMDb
@client.tree.command(name="random", description="Sugere um filme aleatório")
@app_commands.describe(genre="Gênero (opcional)", year="Ano (opcional)")
async def random(interaction: discord.Interaction, genre: str = None, year: str = None):
    await interaction.response.defer()
    movie = client.letterboxd.get_random_movie(genre, year)
    if movie:
        embed = discord.Embed(title=movie['title'], description=movie['synopsis'], url=movie['url'])
        if movie['poster']:
            embed.set_image(url=movie['poster'])
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Nenhum filme encontrado com esses filtros.")

# /trailer [title] - Trailer link from TMDb
@client.tree.command(name="trailer", description="Link do trailer do filme")
@app_commands.describe(title="Título do filme")
async def trailer(interaction: discord.Interaction, title: str):
    await interaction.response.defer()
    url = client.letterboxd.get_trailer_url(title)
    if url:
        await interaction.followup.send(url)
    else:
        await interaction.followup.send("Trailer não encontrado.")

# /user [name] - Scrape Letterboxd user profile
@client.tree.command(name="user", description="Exibe o perfil de um usuário do Letterboxd")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def user(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    profile = client.letterboxd.get_user_profile(name)
    if profile:
        embed = discord.Embed(title=f"Perfil de {name}", url=profile['url'])
        embed.add_field(name="Favoritos", value=", ".join(profile['favorites']), inline=False)
        embed.add_field(name="Filmes Vistos", value=profile['films_watched'], inline=True)
        embed.add_field(name="Nota Média", value=profile['average_rating'], inline=True)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Usuário não encontrado.")

# /last [name] - Recent films from Letterboxd RSS
@client.tree.command(name="last", description="Mostra os últimos filmes logados por um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def last(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    films = client.letterboxd.get_user_recent_films(name)
    if films:
        embed = discord.Embed(title=f"Últimos filmes de {name}")
        for film in films[:5]:
            embed.add_field(name=film['title'], value=f"Nota: {film['rating']}", inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Nenhum filme recente encontrado.")

# /fav [name] - Scrape user favorites
@client.tree.command(name="fav", description="Mostra os 4 filmes favoritos de um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def fav(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    favorites = client.letterboxd.get_user_favorites(name)
    if favorites:
        embed = discord.Embed(title=f"Favoritos de {name}")
        for film in favorites[:4]:
            embed.add_field(name=film['title'], value=f"[Link]({film['url']})", inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Nenhum favorito encontrado.")

# /stats [name] - Scrape user stats
@client.tree.command(name="stats", description="Estatísticas de um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def stats(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    stats = client.letterboxd.get_user_stats(name)
    if stats:
        embed = discord.Embed(title=f"Estatísticas de {name}")
        embed.add_field(name="Filmes Vistos", value=stats['films_watched'], inline=True)
        embed.add_field(name="Nota Média", value=stats['average_rating'], inline=True)
        embed.add_field(name="Diretor Mais Assistido", value=stats['top_director'], inline=False)
        embed.add_field(name="Ator Mais Assistido", value=stats['top_actor'], inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Estatísticas não encontradas.")

# /mostwatched [name] - Placeholder for most-watched stats
@client.tree.command(name="mostwatched", description="Diretor/ator/estúdio mais assistido por um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def mostwatched(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    most_watched = client.letterboxd.get_user_most_watched(name)
    if most_watched:
        embed = discord.Embed(title=f"Mais assistidos de {name}")
        embed.add_field(name="Diretor", value=most_watched['director'], inline=True)
        embed.add_field(name="Ator", value=most_watched['actor'], inline=True)
        embed.add_field(name="Estúdio", value=most_watched['studio'], inline=True)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Dados não encontrados.")

# /rank [server] - Server ranking from SQLite
@client.tree.command(name="rank", description="Ranking de quem mais logou filmes no servidor")
async def rank(interaction: discord.Interaction):
    rankings = client.db.get_server_rankings(interaction.guild.id)
    if rankings:
        embed = discord.Embed(title=f"Ranking de {interaction.guild.name}")
        for i, (user, count) in enumerate(rankings, 1):
            embed.add_field(name=f"{i}. {user}", value=f"Filmes logados: {count}", inline=False)
        await interaction.response.send_message(embed=embed)
    else:
        await interaction.response.send_message("Nenhum dado de ranking disponível.")

# /sorteio [films] - Random film from a list
@client.tree.command(name="sorteio", description="Escolhe um filme aleatório de uma lista")
@app_commands.describe(films="Lista de filmes separados por vírgula")
async def sorteio(interaction: discord.Interaction, films: str):
    import random
    film_list = [f.strip() for f in films.split(",")]
    if film_list:
        chosen = random.choice(film_list)
        await interaction.response.send_message(f"Filme escolhido: **{chosen}**")
    else:
        await interaction.response.send_message("Nenhuma lista de filmes fornecida.")

# /notify on/off [name] - Manage notifications
@client.tree.command(name="notify", description="Ativa/desativa notificações de novos logs de um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd", state="on/off")
async def notify(interaction: discord.Interaction, name: str, state: str):
    if state.lower() == "on":
        client.db.add_notification(interaction.user.id, interaction.guild.id, name)
        await interaction.response.send_message(f"Notificações ativadas para {name}.")
    elif state.lower() == "off":
        client.db.remove_notification(interaction.user.id, interaction.guild.id, name)
        await interaction.response.send_message(f"Notificações desativadas para {name}.")
    else:
        await interaction.response.send_message("Use 'on' ou 'off' para o estado.")

# /watchlist [name] - Scrape user watchlist
@client.tree.command(name="watchlist", description="Mostra filmes recentes na watchlist de um usuário")
@app_commands.describe(name="Nome de usuário no Letterboxd")
async def watchlist(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    watchlist = client.letterboxd.get_user_watchlist(name)
    if watchlist:
        embed = discord.Embed(title=f"Watchlist recente de {name}")
        for film in watchlist[:5]:
            embed.add_field(name=film['title'], value=f"[Link]({film['url']})", inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Watchlist não encontrada.")

# /trending - Trending movies from TMDb
@client.tree.command(name="trending", description="Mostra filmes em alta")
async def trending(interaction: discord.Interaction):
    await interaction.response.defer()
    movies = client.letterboxd.get_trending_movies()
    if movies:
        embed = discord.Embed(title="Filmes em alta")
        for movie in movies[:10]:
            embed.add_field(name=movie['title'], value=f"Nota: {movie['rating']} | [Link]({movie['url']})", inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Nenhum filme em alta encontrado.")

# /oscar [year] - Oscar winners from Wikipedia
@client.tree.command(name="oscar", description="Lista de vencedores do Oscar em um ano")
@app_commands.describe(year="Ano da premiação")
async def oscar(interaction: discord.Interaction, year: str):
    await interaction.response.defer()
    winners = client.letterboxd.get_oscar_winners(year)
    if winners:
        embed = discord.Embed(title=f"Vencedores do Oscar {year}")
        for category, winner in list(winners.items())[:5]:  # Limit for brevity
            embed.add_field(name=category, value=winner, inline=False)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("Dados do Oscar não encontrados para esse ano.")

# /help - List all commands
@client.tree.command(name="help", description="Mostra todos os comandos disponíveis")
async def help(interaction: discord.Interaction):
    embed = discord.Embed(title="Comandos do Letterbotd")
    commands = [
        ("/filme [título]", "Mostra sinopse, pôster, nota média, diretor e link"),
        ("/review [usuário] [filme]", "Puxa a última review do usuário para o filme"),
        ("/random [gênero] [ano]", "Sugere um filme aleatório (opcional: gênero/ano)"),
        ("/trailer [título]", "Link do trailer do filme"),
        ("/user [nome]", "Exibe perfil, stats e favoritos do usuário"),
        ("/last [nome]", "Últimos filmes logados"),
        ("/fav [nome]", "Mostra os 4 filmes favoritos"),
        ("/stats [nome]", "Quantidade de filmes vistos, nota média, diretor/ator mais assistidos"),
        ("/mostwatched [nome]", "Diretor/ator/estúdio mais assistido"),
        ("/rank [servidor]", "Ranking de quem mais logou filmes no servidor"),
        ("/sorteio [lista de filmes]", "Escolhe um filme aleatório de uma lista"),
        ("/notify on/off [nome]", "Ativa/desativa notificações de novos logs"),
        ("/watchlist [nome]", "Filmes recentes na watchlist"),
        ("/trending", "Filmes em alta"),
        ("/oscar [ano]", "Lista de vencedores do Oscar de um ano"),
        ("/help", "Mostra esta lista de comandos")
    ]
    for cmd, desc in commands:
        embed.add_field(name=cmd, value=desc, inline=False)
    await interaction.response.send_message(embed=embed)

client.run(TOKEN)