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

# ===== EMBED PUBBLICO - TUTTI LO VEDONO, ZERO BOTTONI =====
def embed_pubblico(user_id, display_name):
    s = in_shift[user_id]
    uid = str(user_id)
    if s["in_pausa"]:
        elapsed = s["pausa_inizio"] - s["inizio"] - s["totale_pausa"]
        totale = data.get(uid, {}).get("totale_secondi", 0) + elapsed
        totale_ore = int(totale // 3600)
        totale_min = int((totale % 3600) // 60)
        embed = discord.Embed(
            title="⏸️ STAFF IN PAUSA - EMILIA RP",
            description=(
                f"Ciao a tutti! 👋\n\n"
                f"Lo staff **@{display_name}** ha messo in **pausa** il suo servizio per un momento.\n"
                f"Non è andato via, è solo in pausa! 🟡\n\n"
                f"Il suo timer è **fermo** e non sta contando le ore in questo momento.\n"
                f"Per favore **non disturbatelo in DM**, tornerà in servizio tra poco!\n\n"
                f"Quando tornerà, il messaggio diventerà di nuovo verde: **\"@{display_name} è in servizio\"** 🟢\n\n"
                f"Grazie per la comprensione!\n"
                f"- Staff Emilia RP ❤️"
            ),
            color=0xFFAA00
        )
        embed.add_field(name="👮 Staff in pausa", value=f"@{display_name} **è in pausa** ⏸️", inline=False)
        embed.add_field(name="⏱️ Tempo fatto finora in questo shift", value=f"**{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="📊 Totale ore di questo staff in Emilia RP", value=f"**{totale_ore} ore {totale_min} min**", inline=False)
        embed.add_field(name="📅 Data di oggi", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
        embed.add_field(name="🔔 Stato", value="⏸️ IN PAUSA - Timer fermo - Torna presto!", inline=False)
    else:
        elapsed = time.time() - s["inizio"] - s["totale_pausa"]
        totale = data.get(uid, {}).get("totale_secondi", 0) + elapsed
        totale_ore = int(totale // 3600)
        totale_min = int((totale % 3600) // 60)
        embed = discord.Embed(
            title="🟢 STAFF IN SERVIZIO - EMILIA RP",
            description=(
                f"Ciao a tutti! 👋\n\n"
                f"Lo staff **@{display_name}** è ora **in servizio** e pronto ad aiutarvi! 🟢\n\n"
                f"Se avete bisogno di aiuto, ticket, segnalazioni, potete contattarlo!\n"
                f"Il suo timer sta contando le ore in tempo reale!\n\n"
                f"Per favore rispettate lo staff e seguite le regole di Emilia RP.\n"
                f"Buon RP a tutti! ❤️\n\n"
                f"- Staff Emilia RP"
            ),
            color=0x00FF00
        )
        embed.add_field(name="👮 Staff", value=f"@{display_name} **è in servizio**", inline=False)
        embed.add_field(name="⏱️ Tempo in servizio", value=f"# **{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="Ore / Minuti / Secondi", value=f"{int(elapsed//3600)} ore - {int((elapsed%3600)//60)} min - {int(elapsed%60)} sec", inline=False)
        embed.add_field(name="📊 Totale ore di questo staff", value=f"**{totale_ore} ore {totale_min} min**", inline=False)
        embed.add_field(name="📅 Data di oggi", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
    embed.set_footer(text="Emilia RP - Shift Staff | Se hai bisogno di aiuto, contatta uno staff in servizio")
    return embed

# ===== EMBED PRIVATO - SOLO LUI LO VEDE =====
def embed_privato(user_id, display_name):
    s = in_shift[user_id]
    if s["in_pausa"]:
        elapsed = s["pausa_inizio"] - s["inizio"] - s["totale_pausa"]
        embed = discord.Embed(title="⏸️ TU SEI IN PAUSA", color=0xFFAA00)
        embed.add_field(name="Stato", value="⏸️ Sei in pausa - timer fermo", inline=False)
        embed.add_field(name="⏱️ Il tuo tempo", value=f"**{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="Premi sotto per tornare!", value="Solo tu vedi questo messaggio e i bottoni", inline=False)
    else:
        elapsed = time.time() - s["inizio"] - s["totale_pausa"]
        embed = discord.Embed(title="🟢 IL TUO SHIFT - EMILIA RP", color=0x00FF00)
        embed.add_field(name="👮 Tu", value=f"{display_name} sei in servizio", inline=False)
        embed.add_field(name="⏱️ Il tuo tempo", value=f"# **{format_tempo(elapsed)}**", inline=False)
        embed.add_field(name="Controlli", value="Solo tu vedi questi bottoni. Gli altri vedono solo che sei in servizio!", inline=False)
    return embed

# ===== VISTA PRIVATA - PAUSA: SOLO 1 BOTTONE =====
class PrivatoPausaView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id

    @discord.ui.button(label="▶️ RITORNA IN SERVIZIO", style=discord.ButtonStyle.green)
    async def ritorna(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Non è il tuo shift!", ephemeral=True)
            return
        s = in_shift.get(self.user_id)
        if not s:
            return
        s["totale_pausa"] += time.time() - s["pausa_inizio"]
        s["in_pausa"] = False
        try:
            await s["msg_pubblico"].edit(embed=embed_pubblico(self.user_id, interaction.user.display_name))
        except:
            pass
        try:
            await s["msg_privato"].edit(embed=embed_privato(self.user_id, interaction.user.display_name), view=PrivatoShiftView(self.user_id))
        except:
            pass
        await interaction.response.send_message("✅ Sei tornato in servizio!", ephemeral=True)

# ===== VISTA PRIVATA - SHIFT: 2 BOTTONI =====
class PrivatoShiftView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id

    @discord.ui.button(label="⏸️ PAUSA", style=discord.ButtonStyle.blurple)
    async def pausa(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Non è il tuo shift!", ephemeral=True)
            return
        s = in_shift.get(self.user_id)
        if not s:
            return
        s["in_pausa"] = True
        s["pausa_inizio"] = time.time()
        try:
            await s["msg_pubblico"].edit(embed=embed_pubblico(self.user_id, interaction.user.display_name))
        except:
            pass
        try:
            await s["msg_privato"].edit(embed=embed_privato(self.user_id, interaction.user.display_name), view=PrivatoPausaView(self.user_id))
        except:
            pass
        await interaction.response.send_message("⏸️ Sei in pausa! Il timer è fermo.", ephemeral=True)

    @discord.ui.button(label="⏹️ SPEGNI SERVIZIO", style=discord.ButtonStyle.red)
    async def spegni(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Non è il tuo shift!", ephemeral=True)
            return
        s = in_shift.pop(self.user_id, None)
        if not s:
            return
        if s["in_pausa"]:
            s["totale_pausa"] += time.time() - s["pausa_inizio"]
        durata = time.time() - s["inizio"] - s["totale_pausa"]
        uid = str(self.user_id)
        if uid not in data:
            data[uid] = {"totale_secondi": 0, "shifts": []}
        data[uid]["totale_secondi"] += durata
        data[uid]["shifts"].append({"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "durata": int(durata)})
        salva()
        giorni, ore, minuti, mesi, anni = format_totale(data[uid]["totale_secondi"])
        embed_fine = discord.Embed(
            title="⏹️ SHIFT FINITO - EMILIA RP",
            description=f"Ciao a tutti!\n\nLo staff **@{interaction.user.display_name}** ha finito il suo servizio. Grazie per il tuo lavoro! ❤️\n\nSe avete bisogno di aiuto, contattate un altro staff in servizio.",
            color=0xFF0000
        )
        embed_fine.add_field(name="👮 Staff", value=f"@{interaction.user.display_name} **ha finito il servizio**", inline=False)
        embed_fine.add_field(name="⏱️ Questo shift", value=f"**{format_tempo(durata)}**", inline=False)
        embed_fine.add_field(name="📊 Totale ore", value=f"{int(data[uid]['totale_secondi']//3600)} ore {int((data[uid]['totale_secondi']%3600)//60)} min", inline=False)
        embed_fine.add_field(name="📅 Totale", value=f"{giorni} giorni | {mesi} mesi | {anni} anni", inline=False)
        try:
            await s["msg_pubblico"].edit(embed=embed_fine, view=None)
        except:
            pass
        try:
            await s["msg_privato"].edit(embed=discord.Embed(title="⏹️ SHIFT FINITO", description=f"Hai fatto **{format_tempo(durata)}**\nPunto, finito!", color=0xFF0000), view=None)
        except:
            pass
        await interaction.response.send_message(f"✅ Shift finito! Hai fatto **{format_tempo(durata)}**", ephemeral=True)

# ===== MENU /shift - 2 BOTTONI =====
class ShiftMenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="👁️ VISUALIZZA LE TUE ORE", style=discord.ButtonStyle.grey)
    async def visualizza(self, interaction: discord.Interaction, button: discord.ui.Button):
        uid = str(interaction.user.id)
        totale = data.get(uid, {}).get("totale_secondi", 0)
        giorni, ore, minuti, mesi, anni = format_totale(totale)
        embed = discord.Embed(title="📊 LE TUE ORE - EMILIA RP", color=0x0099FF)
        embed.add_field(name="👮 Staff", value=interaction.user.display_name, inline=False)
        embed.add_field(name="⏱️ TOTALE", value=f"# **{int(totale//3600)} ore {int((totale%3600)//60)} min {int(totale%60)} sec**", inline=False)
        embed.add_field(name="📅 Giorni", value=f"**{giorni}**", inline=True)
        embed.add_field(name="📅 Mesi", value=f"**{mesi}**", inline=True)
        embed.add_field(name="📅 Anni", value=f"**{anni}**", inline=True)
        embed.add_field(name="Shift fatti", value=f"**{len(data.get(uid, {}).get('shifts', []))}**", inline=False)
        if data.get(uid, {}).get("shifts"):
            ultimi = data[uid]["shifts"][-5:]
            lista = "\n".join([f"• {x['data']} - {format_tempo(x['durata'])}" for x in ultimi])
            embed.add_field(name="Ultimi shift:", value=lista, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="▶️ AVVIA SHIFT", style=discord.ButtonStyle.green)
    async def avvia(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id in in_shift:
            await interaction.response.send_message("⚠️ Hai già uno shift in corso!", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        in_shift[interaction.user.id] = {
            "inizio": time.time(),
            "pausa_inizio": 0,
            "totale_pausa": 0,
            "in_pausa": False,
            "msg_pubblico": None,
            "msg_privato": None,
        }
        msg_pub = await interaction.channel.send(embed=embed_pubblico(interaction.user.id, interaction.user.display_name))
        in_shift[interaction.user.id]["msg_pubblico"] = msg_pub
        try:
            dm = await interaction.user.create_dm()
            msg_priv = await dm.send(embed=embed_privato(interaction.user.id, interaction.user.display_name), view=PrivatoShiftView(interaction.user.id))
        except:
            msg_priv = await interaction.followup.send(embed=embed_privato(interaction.user.id, interaction.user.display_name), view=PrivatoShiftView(interaction.user.id), ephemeral=True)
        in_shift[interaction.user.id]["msg_privato"] = msg_priv
        await interaction.followup.send(f"✅ Shift avviato!\n📢 In chat tutti vedono che sei in servizio (senza bottoni)\n📩 In DM hai ricevuto i TUOI bottoni Pausa / Spegni!", ephemeral=True)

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
        if s["in_pausa"]:
            continue
        try:
            user = bot.get_user(user_id)
            nome = user.display_name if user else "Staff"
            await s["msg_pubblico"].edit(embed=embed_pubblico(user_id, nome))
            try:
                await s["msg_privato"].edit(embed=embed_privato(user_id, nome), view=PrivatoShiftView(user_id))
            except:
                pass
        except:
            pass

@bot.tree.command(name="shift", description="Shift Staff Emilia RP")
async def shift(interaction: discord.Interaction):
    embed = discord.Embed(title="👮 SHIFT STAFF - EMILIA RP", color=0x0099FF)
    embed.add_field(name="Cosa vuoi fare?", value="👁️ **Visualizza le tue ore** - vedi quante ore hai fatto\n▶️ **Avvia shift** - inizia a contare ore / minuti / secondi", inline=False)
    embed.set_footer(text="Emilia RP - Sistema Shift Staff")
    await interaction.response.send_message(embed=embed, view=ShiftMenuView())

bot.run(TOKEN)
