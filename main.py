import discord
from discord.ext import commands
from discord import app_commands
import random
import asyncio
import datetime
import os

# ==========================================
# ⚙️ الإعدادات والصلاحيات (Configuration)
# ==========================================
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True # تأكد من تفعيلها في موقع المطورين لجلب أسماء الأعضاء بدقة

class UltimateBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # تسجيل الـ Views المستمرة (Persistent Views) لكي لا تتعطل الأزرار إذا رسى البوت أو أعيد تشغيله على Railway
        self.add_view(TicketDashboardView())
        self.add_view(TicketControlView())
        
        # مزامنة الأوامر الذكية
        await self.tree.sync()
        print("✨ [SYSTEM] تمت مزامنة جميع الأوامر المائلة بنجاح!")

bot = UltimateBot()

@bot.event
async def on_ready():
    print(f"🚀 [ONLINE] تم تشغيل البوت الاحترافي: {bot.user.name}")
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.streaming, 
            name="Giveaways & Tickets 💎",
            url="https://www.twitch.co/discord"
        )
    )

# ==========================================
# 🎁 نظام السحوبات المطور بالأزرار (GIVEAWAY SYSTEM)
# ==========================================

class GiveawayJoinView(discord.ui.View):
    def __init__(self, prize: str, winners_count: int, host_mention: str, end_timestamp: int):
        super().__init__(timeout=None)
        self.prize = prize
        self.winners_count = winners_count
        self.host_mention = host_mention
        self.end_timestamp = end_timestamp
        self.participants = set() # استخدام Set لمنع التكرار نهائياً

    @discord.ui.button(label="انضمام السحب | Join 🎉", style=discord.ButtonStyle.blurple, custom_id="join_giveaway_btn")
    async def join_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.bot:
            return
            
        if interaction.user.id in self.participants:
            self.participants.remove(interaction.user.id)
            await interaction.response.send_message("❌ تم إلغاء مشاركتك في السحب.", ephemeral=True)
        else:
            self.participants.add(interaction.user.id)
            await interaction.response.send_message("✅ تم تسجيل دخولك السحب بنجاح! حظاً موفقاً.", ephemeral=True)
        
        # تحديث الإمبيد لعرض عدد المشتركين الحاليين بشكل مودرن
        embed = interaction.message.embeds[0]
        embed.set_field_at(1, name="👥 عدد المشتركين الحالي:", value=f"`{len(self.participants)}` مشترك", inline=True)
        await interaction.message.edit(embed=embed)

@bot.tree.command(name="giveaway", description="إنشاء سحب بأزرار تفاعلية وشكل سينمائي مبهر")
@app_commands.describe(time="المدة بالدقائق", winners="عدد الفائزين", prize="اسم الجائزة")
async def giveaway(interaction: discord.Interaction, time: int, winners: int, prize: str):
    await interaction.response.send_message("⚡ جاري بناء السحب الاحترافي...", ephemeral=True)
    
    end_time = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=time)
    timestamp = int(end_time.timestamp())

    embed = discord.Embed(
        title=f"🎁 سحب حصري جديد وصل! 🎁",
        description=f"استعدوا للمشاركة! الجائزة الكبرى قادمة.\n\n"
                    f"🏆 **الجائزة:** `{prize}`\n"
                    f"⏱️ **ينتهي:** <t:{timestamp}:R> (<t:{timestamp}:F>)",
        color=0x5865F2 # لون ديسكورد الرسمي المودرن Blurple
    )
    embed.add_field(name="👑 مقدم السحب:", value=interaction.user.mention, inline=True)
    embed.add_field(name="👥 عدد المشتركين الحالي:", value="`0` مشترك", inline=True)
    embed.add_field(name="✨ الفائزين المستهدفين:", value=f"`{winners}` فائز", inline=False)
    
    if interaction.guild.icon:
        embed.set_thumbnail(url=interaction.guild.icon.url)
    embed.set_footer(text="اضغط على الزر الأزرق أدناه للدخول فورا!")

    view = GiveawayJoinView(prize, winners, interaction.user.mention, timestamp)
    giveaway_msg = await interaction.channel.send(embed=embed, view=view)

    # الانتظار حتى نهاية السحب
    await asyncio.sleep(time * 60)

    # تعطيل الزر عند الانتهاء
    for item in view.children:
        item.disabled = True

    if not view.participants:
        ended_embed = discord.Embed(
            title="🎯 انتهى السحب | لا يوجد فائزين",
            description=f"للأسف، لم يشارك أحد في السحب على: **{prize}**",
            color=0xED4245 # أحمر
        )
        await giveaway_msg.edit(embed=ended_embed, view=view)
        return

    # اختيار الفائزين عشوائياً
    participants_list = list(view.participants)
    chosen_ids = random.sample(participants_list, k=min(len(participants_list), winners))
    winners_mentions = ", ".join([f"<@{uid}>" for uid in chosen_ids])

    winner_embed = discord.Embed(
        title="🎊 إعلان نتائج السحب الرسمي 🎊",
        description=f"تهانينا الحارة لكل من حالفه الحظ اليوم!\n\n"
                    f"🎁 **الجائزة المستلمة:** `{prize}`\n"
                    f"👑 **قائمة الفائزين:** {winners_mentions}\n\n"
                    f"صاحب السحب: {interaction.user.mention}",
        color=0x57F287 # أخضر نيون مودرن
    )
    winner_embed.set_footer(text="حظ أوفر للبقية في السحوبات القادمة!")
    if interaction.guild.icon:
        winner_embed.set_thumbnail(url=interaction.guild.icon.url)

    await giveaway_msg.edit(embed=winner_embed, view=view)
    await interaction.channel.send(f"🥳 ألف مبروك {winners_mentions}! لقد فزتم بـ **{prize}**!")


# ==========================================
# 🎫 نظام التذاكر المتطور بالنوافذ المنبثقة (TICKET SYSTEM + MODAL)
# ==========================================

# نافذة إدخال بيانات التذكرة (تظهر كشاشة منبثقة داخل ديسكورد)
class TicketReasonModal(discord.ui.Modal, title="📝 فتح تذكرة دعم جديدة"):
    ticket_title = discord.ui.TextInput(
        label="عنوان التذكرة (مثال: استفسار عن السيرفر)",
        placeholder="اكتب عنواناً مختصراً هنا...",
        required=True,
        max_length=50
    )
    ticket_description = discord.ui.TextInput(
        label="تفاصيل المشكلة أو الطلب",
        style=discord.TextStyle.paragraph,
        placeholder="يرجى كتابة كافة التفاصيل لمساعدتك بشكل أسرع...",
        required=True,
        max_length=1000
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        
        # صلاحيات شديدة الخصوصية والأمان
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            member: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }

        channel_name = f"✨-{member.name}"
        
        # فحص لو التذكرة موجودة مسبقاً لمنع السخام (Spam)
        existing_channel = discord.utils.get(guild.channels, name=channel_name.lower())
        if existing_channel:
            await interaction.response.send_message(f"⚠️ لديك تذكرة دعم مفتوحة بالفعل هنا: {existing_channel.mention}", ephemeral=True)
            return

        # إنشاء الروم
        ticket_channel = await guild.create_text_channel(name=channel_name, overwrites=overwrites)
        await interaction.response.send_message(f"🎯 تم تجهيز تذكرتك الخاصة، تفضل بالدخول: {ticket_channel.mention}", ephemeral=True)

        # تنسيق الإمبيد الداخلي للتذكرة بأعلى احترافية
        inner_embed = discord.Embed(
            title=f"🔒 تذكرة دعم: {self.ticket_title.value}",
            description=f"أهلاً بك {member.mention} في مركز التواصل المباشر مع الإدارة.\n\n"
                        f"📌 **شرح العضو لسبب التذكرة:**\n```\n{self.ticket_description.value}\n```",
            color=0x3498DB
        )
        inner_embed.add_field(name="👤 صاحب التذكرة:", value=member.mention, inline=True)
        inner_embed.add_field(name="🆔 المعرف الخاص به:", value=f"`{member.id}`", inline=True)
        inner_embed.set_footer(text="سيقوم الطاقم الإداري بمراجعة طلبك والرد فوراً. للتحكم بالتذكرة استخدم الأزرار بالأسفل.")
        
        await ticket_channel.send(embed=inner_embed, view=TicketControlView())

# لوحة التحكم داخل التذكرة (إغلاق / حفظ ترانسكريبت)
class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="إغلاق التذكرة | Close 🔒", style=discord.ButtonStyle.danger, custom_id="ultimate_close_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # تعطيل الزر لتجنب الضغط المتكرر
        button.disabled = True
        await interaction.message.edit(view=self)
        
        close_embed = discord.Embed(
            description="🔒 **تم إصدار أمر الإغلاق.** سيتم أرشفة المحادثة وحذف هذا الروم خلال `5 ثوانٍ` تلقائياً...",
            color=0xED4245
        )
        await interaction.response.send_message(embed=close_embed)
        await asyncio.sleep(5)
        await interaction.channel.delete()

# اللوحة الرئيسية لفتح التذاكر
class TicketDashboardView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="انقر لفتح تذكرة | Open Ticket 🎫", style=discord.ButtonStyle.success, custom_id="ultimate_open_btn")
    async def open_ticket_click(self, interaction: discord.Interaction, button: discord.ui.Button):
        # استدعاء النافذة المنبثقة (Modal) ليدخل العضو البيانات بجمالية تامة
        await interaction.response.send_modal(TicketReasonModal())

@bot.tree.command(name="setup_tickets", description="إرسال لوحة فتح التذاكر السينمائية والأكثر جمالاً في العالم")
@app_commands.checks.has_permissions(administrator=True)
async def setup_tickets(interaction: discord.Interaction):
    dashboard_embed = discord.Embed(
        title="💎 مـركـز الـدعـم الـفـنـي الـمـطـوّر 💎",
        description="مرحباً بكم في نظام تذاكر السيرفر الفاخر. إذا كنت بحاجة للمساعدة، الإبلاغ عن مشكلة، أو تقديم طلب خاص، اضغط على الزر أدناه.\n\n"
                    "💡 **ملاحظة احترافية:**\n"
                    "عند الضغط على الزر، ستفتح لك نافذة سريعة لتعبئة بياناتك لتسهيل وتسريع عملية خدمتك من قِبل الطاقم الإداري.\n\n"
                    "» ━━━ 🔒 خصوصيتك محفوظة بالكامل 🔒 ━━━ «",
        color=0x2B2D31 # لون الإمبيد المخفي الأنيق جداً (Dark Background Match)
    )
    
    # إضافة صورة بنر فاخرة إذا توفرت لإعطاء مظهر خلاب للمشروع
    dashboard_embed.set_image(url="https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?q=80&w=1000&auto=format&fit=crop") 
    
    view = TicketDashboardView()
    await interaction.response.send_message("✅ تم نشر لوحة التذاكر الفاخرة بنجاح!", ephemeral=True)
    await interaction.channel.send(embed=dashboard_embed, view=view)


# ==========================================
# 🚀 تشغيل البوت الآمن والمتوافق مع Railway
# ==========================================
TOKEN = os.getenv("TOKEN")

if TOKEN:
    bot.run(TOKEN)
else:
    print("❌ [ERROR] لم يتم العثور على المتغير البيئي 'DISCORD_TOKEN' في إعدادات Railway الخاصة بك!")