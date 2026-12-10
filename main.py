import discord
from discord.ext import commands, tasks
import os, json, time
from datetime import datetime

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

try:
    with open("shifts.json", "r") as f:
        data = json.load(f)
except:
    data = {}

def salva():
    with open("shifts.json", "w") as f:
        json.dump(data, f)

def format_tempo(s):
    s = int(s)
    return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"

def format_totale(s):
    s = int(s)
    giorni = s // 86400
    ore = (s % 86400) // 3600
    minuti = (s % 3600) // 60
    mesi = giorni // 30
    anni = mesi // 12
    return giorni, ore, minuti, mesi, anni

in_shift = {}

def embed_shift(user_id):
    s = in_shift[user_id]
    ping = f"<@{user_id}>"
    if s["in_pausa"]:
        elapsed = s["pausa_inizio"] - s["inizio"] - s["totale_pausa"]
        embed = discord.Embed(title="⏸️ STAFF IN PAUSA - EMILIA RP", color=0xFFAA00)
        embed.add_field(name="👮 Staff", value=f"{ping} è in pausa", inline=False)
        embed.add_field(name="⏱️ Tempo", value=f"**{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="📝 Nota", value="Timer fermo. Torna presto!", inline=False)
        embed.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
    else:
        elapsed = time.time() - s["inizio"] - s["totale_pausa"]
        embed = discord.Embed(title="🟢 STAFF IN SERVIZIO - EMILIA RP", color=0x00FF00)
        embed.add_field(name="👮 Staff", value=f"{ping} è in servizio", inline=False)
        embed.add_field(name="⏱️ Tempo", value=f"# **{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="📝 Nota", value="Se hai bisogno di aiuto, contattalo!", inline=False)
        embed.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
    return embed

class PausaView(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=None)
        self.owner_id = owner_id

    @discord.ui.button(label="▶️ RITORNA IN SERVIZIO", style=discord.ButtonStyle.green)
    async def ritorna(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Non puoi! Solo chi ha avviato lo shift può cliccare!", ephemeral=True)
            return
        s = in_shift.get(self.owner_id)
        if not s:
            return
        s["totale_pausa"] += time.time() - s["pausa_inizio"]
        s["in_pausa"] = False
        await interaction.response.defer()
        await s["message"].edit(embed=embed_shift(self.owner_id), view=ShiftView(self.owner_id))

class ShiftView(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=None)
        self.owner_id = owner_id

    @discord.ui.button(label="⏸️ PAUSA", style=discord.ButtonStyle.blurple)
    async def pausa(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Non puoi! Solo chi ha avviato lo shift può cliccare!", ephemeral=True)
            return
        s = in_shift.get(self.owner_id)
        if not s:
            return
        s["in_pausa"] = True
        s["pausa_inizio"] = time.time()
        await interaction.response.defer()
        await s["message"].edit(embed=embed_shift(self.owner_id), view=PausaView(self.owner_id))

    @discord.ui.button(label="⏹️ SPEGNI SERVIZIO", style=discord.ButtonStyle.red)
    async def spegni(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Non puoi! Solo chi ha avviato lo shift può cliccare!", ephemeral=True)
            return
        s = in_shift.pop(self.owner_id, None)
        if not s:
            return
        if s["in_pausa"]:
            s["totale_pausa"] += time.time() - s["pausa_inizio"]
        durata = time.time() - s["inizio"] - s["totale_pausa"]
        uid = str(self.owner_id)
        if uid not in data:
            data[uid] = {"totale_secondi": 0, "shifts": []}
        data[uid]["totale_secondi"] += durata
        data[uid]["shifts"].append({"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "durata": int(durata)})
        salva()
        embed = discord.Embed(title="⏹️ SHIFT FINITO - EMILIA RP", color=0xFF0000)
        embed.add_field(name="👮 Staff", value=f"<@{self.owner_id}> ha finito il servizio", inline=False)
        embed.add_field(name="⏱️ Questo shift", value=f"**{format_tempo(durata)}**", inline=False)
        embed.add_field(name="📝 Nota", value="Grazie per il servizio!", inline=False)
        embed.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
        await interaction.response.defer()
        await s["message"].edit(embed=embed, view=None)

class MenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="👁️ VISUALIZZA LE TUE ORE", style=discord.ButtonStyle.grey)
    async def visualizza(self, interaction: discord.Interaction, button: discord.ui.Button):
        uid = str(interaction.user.id)
        totale = data.get(uid, {}).get("totale_secondi", 0)
        giorni, ore, minuti, mesi, anni = format_totale(totale)
        embed = discord.Embed(title="📊 LE TUE ORE - EMILIA RP", color=0x0099FF)
        embed.add_field(name="👮 Staff", value=f"<@{interaction.user.id}>", inline=False)
        embed.add_field(name="⏱️ TOTALE", value=f"# **{int(totale//3600)} ore {int((totale%3600)//60)} min {int(totale%60)} sec**", inline=False)
        embed.add_field(name="📅 Giorni / Mesi / Anni", value=f"{giorni} giorni | {mesi} mesi | {anni} anni", inline=False)
        embed.add_field(name="Shift fatti", value=f"**{len(data.get(uid, {}).get('shifts', []))}**", inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="▶️ AVVIA SHIFT", style=discord.ButtonStyle.green)
    async def avvia(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id in in_shift:
            await interaction.response.send_message("⚠️ Hai già uno shift in corso!", ephemeral=True)
            return
        await interaction.response.defer()
        in_shift[interaction.user.id] = {
            "inizio": time.time(),
            "pausa_inizio": 0,
            "totale_pausa": 0,
            "in_pausa": False,
            "message": None,
        }
        msg = await interaction.channel.send(embed=embed_shift(interaction.user.id), view=ShiftView(interaction.user.id))
        in_shift[interaction.user.id]["message"] = msg
        await interaction.followup.send("✅ Shift avviato!", ephemeral=True)

@bot.event
async def on_ready():
    print(f"Bot Shift Emilia RP online: {bot.user}")
    try:
        await bot.tree.sync()
    except Exception as e:
        print(e)
    update_loop.start()

@tasks.loop(seconds=5)
async def update_loop():
    for user_id, s in list(in_shift.items()):
        if s["in_pausa"] or not s.get("message"):
            continue
        try:
            await s["message"].edit(embed=embed_shift(user_id), view=ShiftView(user_id))
        except:
            pass

@bot.tree.command(name="shift", description="Shift Staff Emilia RP")
async def shift(interaction: discord.Interaction):
    embed = discord.Embed(title="👮 SHIFT STAFF - EMILIA RP", color=0x0099FF)
    embed.add_field(name="Cosa vuoi fare?", value="👁️ Visualizza le tue ore\n▶️ Avvia shift", inline=False)
    await interaction.response.send_message(embed=embed, view=MenuView())

bot.run(TOKEN)
