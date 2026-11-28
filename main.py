import discord
from discord.ext import commands
import datetime
import os

# VARIABLES DI RAILWAY
TOKEN = os.getenv("DISCORD_TOKEN")
PANEL_CHANNEL_ID = int(os.getenv("PANEL_CHANNEL_ID", "0"))

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

servizi = {}

def format_tempo(secondi_totali):
    secondi_totali = int(secondi_totali)
    ore = secondi_totali // 3600
    minuti = (secondi_totali % 3600) // 60
    secondi = secondi_totali % 60
    return f"{ore:02d}h {minuti:02d}m {secondi:02d}s"

class PannelloGICO(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    # 1. ENTRA IN SERVIZIO
    @discord.ui.button(label="Entra in Servizio", style=discord.ButtonStyle.success, custom_id="entra", emoji="🟢")
    async def entra(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        if user_id in servizi and servizi[user_id]["attivo"]:
            await interaction.response.send_message("❌ Sei già in servizio!", ephemeral=True)
            return
        
        servizi[user_id] = {
            "attivo": True,
            "in_pausa": False,
            "inizio": datetime.datetime.now(),
            "totale_secondi": 0,
            "nome": interaction.user.display_name
        }
        embed = discord.Embed(
            title="🟢 GDF - GICO | SERVIZIO INIZIATO",
            description=f"**{interaction.user.mention}** è entrato in servizio!",
            color=discord.Color.green()
        )
        embed.add_field(name="🕒 Ora inizio", value=datetime.datetime.now().strftime("%H:%M:%S"), inline=False)
        embed.set_footer(text="GDF - Guardia di Finanza | GICO")
        # SOLO CHI HA PREMUTO LO VEDE
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # 2. PAUSA
    @discord.ui.button(label="Pausa", style=discord.ButtonStyle.secondary, custom_id="pausa", emoji="⏸️")
    async def pausa(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        if user_id not in servizi or not servizi[user_id]["attivo"]:
            await interaction.response.send_message("❌ Non sei in servizio!", ephemeral=True)
            return
        if servizi[user_id]["in_pausa"]:
            await interaction.response.send_message("❌ Sei già in pausa!", ephemeral=True)
            return
        
        ora = datetime.datetime.now()
        delta = (ora - servizi[user_id]["inizio"]).total_seconds()
        servizi[user_id]["totale_secondi"] += delta
        servizi[user_id]["in_pausa"] = True

        embed = discord.Embed(
            title="⏸️ GDF - GICO | SERVIZIO IN PAUSA",
            description="Hai messo in pausa il servizio.",
            color=discord.Color.orange()
        )
        embed.add_field(name="⏱️ Tempo fatto fino ad ora", value=format_tempo(servizi[user_id]["totale_secondi"]), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # 3. CONTINUA SERVIZIO
    @discord.ui.button(label="Continua Servizio", style=discord.ButtonStyle.primary, custom_id="continua", emoji="▶️")
    async def continua(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        if user_id not in servizi or not servizi[user_id]["attivo"]:
            await interaction.response.send_message("❌ Non sei in servizio!", ephemeral=True)
            return
        if not servizi[user_id]["in_pausa"]:
            await interaction.response.send_message("❌ Non sei in pausa!", ephemeral=True)
            return
        
        servizi[user_id]["inizio"] = datetime.datetime.now()
        servizi[user_id]["in_pausa"] = False

        embed = discord.Embed(
            title="▶️ GDF - GICO | SERVIZIO RIPRESO",
            description="Hai ripreso il servizio!",
            color=discord.Color.blue()
        )
        embed.add_field(name="⏱️ Tempo già fatto", value=format_tempo(servizi[user_id]["totale_secondi"]), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # 4. SPEGNI SERVIZIO
    @discord.ui.button(label="Spegni Servizio", style=discord.ButtonStyle.danger, custom_id="spegni", emoji="🔴")
    async def spegni(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = interaction.user.id
        if user_id not in servizi or not servizi[user_id]["attivo"]:
            await interaction.response.send_message("❌ Non sei in servizio!", ephemeral=True)
            return
        
        if not servizi[user_id]["in_pausa"]:
            ora = datetime.datetime.now()
            delta = (ora - servizi[user_id]["inizio"]).total_seconds()
            servizi[user_id]["totale_secondi"] += delta

        totale = servizi[user_id]["totale_secondi"]
        del servizi[user_id]

        embed = discord.Embed(
            title="🔴 GDF - GICO | SERVIZIO TERMINATO",
            description="Hai terminato il servizio.",
            color=discord.Color.red()
        )
        embed.add_field(name="⏱️ Tempo totale di servizio", value=f"**{format_tempo(totale)}**", inline=False)
        embed.set_footer(text="GDF - Guardia di Finanza | GICO - Grazie per il servizio")
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.event
async def on_ready():
    print(f"Bot online come {bot.user} - GDF GICO")
    try:
        synced = await bot.tree.sync()
        print(f"Sincronizzati {len(synced)} comandi /")
    except Exception as e:
        print(e)

# CMD IN CANALE A PARTE -> SPAWNA LI
@bot.tree.command(name="pannello", description="Spawna il pannello servizio GDF GICO nel canale pannelli")
async def pannello(interaction: discord.Interaction):
    canale_pannello = bot.get_channel(PANEL_CHANNEL_ID)

    if canale_pannello is None:
        await interaction.response.send_message("❌ Errore: PANEL_CHANNEL_ID sbagliato su Railway!", ephemeral=True)
        return

    embed = discord.Embed(
        title="🇮🇹 GDF - GUARDIA DI FINANZA | GICO",
        description="**PANNELLO SERVIZIO**\n\nUsa i bottoni qui sotto per gestire il tuo servizio.\nIl bot conterà automaticamente secondi, minuti e ore.\n\n*I messaggi di conferma li vedi solo tu.*",
        color=discord.Color.gold()
    )
    embed.add_field(name="🟢 Entra in Servizio", value="Inizia a contare il tempo", inline=False)
    embed.add_field(name="⏸️ Pausa", value="Metti in pausa senza chiudere", inline=False)
    embed.add_field(name="▶️ Continua Servizio", value="Riprendi da dove eri rimasto", inline=False)
    embed.add_field(name="🔴 Spegni Servizio", value="Chiudi e vedi il totale", inline=False)
    embed.set_footer(text="GDF - GICO | Sistema Servizi")

    # Spawna nel canale a parte
    await canale_pannello.send(embed=embed, view=PannelloGICO())
    
    # A te dice solo OK, solo tu lo vedi
    await interaction.response.send_message(f"✅ Pannello spawnato in {canale_pannello.mention}!", ephemeral=True)

bot.run(TOKEN)
