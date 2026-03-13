# atlaschain.py
# Atlaschain Bot - VERSION 16 (FIXED AUTO PAYOUT & DEBUG LOGS)
# Currency: Atlaschain Points (AP) / BRL (R$)
# Language: Portuguese (PT-BR) & English (EN)

import os
import telebot
from telebot import types
import logging
import time
import sys
import threading
import requests
import json
import re
import io
from datetime import datetime, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session
from sqlalchemy.sql import func
from flask import Flask, request, jsonify

# --- Instalação Automática de Dependências ---
def install_dependencies():
    try:
        import telebot
        import sqlalchemy
        import flask
        import requests
    except ImportError:
        os.system(f"{sys.executable} -m pip install pyTelegramBotAPI sqlalchemy flask requests")
        os.execv(sys.executable, ['python3'] + sys.argv)

install_dependencies()

# --- Logging Configuration ---
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot_debug.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# --- Settings and Constants ---
TELEGRAM_BOT_TOKEN = "8350674680:AAE4IiN-zPGSNjd-tqhWJxGkNFIGYuR-Kug"
BOT_NAME = "Atlaschain"
ADMIN_IDS = [7365028334, 7751043825]
OFFICIAL_WALLET = "0x072EfdA7deE328730ff533890FD5c1402a4d0F92" 

# KirvusPay Credentials
KIRVUS_CLIENT_ID = "jvmmonteiroo_z8kd8va3p7prwb99"
KIRVUS_CLIENT_SECRET = "op8pllp83myoayjgiu708ig9nh3tmi9zdgsv19npdx20qb18pikivaxk0afw479n"
KIRVUS_BASE_URL = "https://app.kirvuspay.com.br/api/v1"

# Economy
POWERCOIN_PER_BRL = 1000.0
WELCOME_IMAGE_URL = "https://carder.top/imagens/1773250041517-58819195.jpg"

# --- TRADUÇÕES ---
TRANSLATIONS = {
    'pt': {
        'welcome': f"👋 **Bem-vindo ao universo {BOT_NAME}!**\n\nEstamos felizes em ter você aqui. Pronto para começar sua jornada de mineração e acumular **Atlaschain Points (AP)**? 🚀",
        'main_menu': "🏠 **Menu Principal**\n\nEscolha uma das opções abaixo para gerenciar sua conta e mineração:",
        'btn_mining': "⛏️ MINERAÇÃO",
        'btn_invest': "📈 INVESTIR",
        'btn_ranking': "🏆 RANKING",
        'btn_referral': "👥 INDICAR",
        'btn_profile': "👤 PERFIL",
        'btn_withdraw': "💰 SACAR",
        'mining_status': "⛏️ **Status da Mineração**\n\nEstado: {status}\nSaldo Atual: `{balance:,.2f} AP` 💎\nTempo Restante: `{expiry}` ⏳",
        'active': "Ativa ✅",
        'inactive': "Inativa ❌",
        'invest_choice': "📈 **Oportunidades de Investimento**\n\nSelecione um dos pacotes abaixo para potencializar seus ganhos:",
        'payment_method': "💳 **Método de Pagamento**\n\nComo você deseja realizar seu investimento?",
        'crypto_pay': "💠 **Pagamento via Cripto**\n\n📦 Pacote: {pack}\n💰 Valor: `{val:.2f} USDT`\n🌐 Rede: BEP-20\n📥 Carteira: `{wallet}`\n\nPor favor, realize o envio e cole a **HASH** da transação abaixo para verificação.",
        'pix_pay': "📱 **Pagamento via PIX**\n\n💰 Valor: `R$ {val:.2f}`\n\nUtilize o código 'Copia e Cola' abaixo no seu banco:\n\n`{qr}`",
        'withdraw_title': "💰 **Solicitação de Saque**\n\n💵 Saldo Disponível: `R$ {val:.2f}`\n📉 Mínimo Necessário: `R$ {min:.2f}`\n\nSeu sucesso financeiro começa aqui! ✨",
        'withdraw_btn': "💸 Realizar Saque",
        'withdraw_blocked': "🚫 **Aviso:** Sua função de saque está temporariamente suspensa. Entre em contato com o suporte.",
        'withdraw_wait': "⏳ **Aguarde!** Você realizou um saque recentemente. Para garantir a segurança do sistema, é necessário aguardar **48 horas** entre os pedidos.\n\nPróximo saque disponível em: `{time}`",
        'profile_title': "👤 **Seu Perfil de Minerador**\n\n🆔 ID: `{id}`\n💎 Saldo: `{bal:,.2f} AP`\n⚡ Taxa: `{rate:,.2f} AP/h`\n\n📊 **Histórico:**\n📈 Total Investido: `R$ {inv:.2f}`\n💸 Total Sacado: `R$ {wd:.2f}`",
        'referral_title': "👥 **Programa de Indicações**\n\nConvide seus amigos e ganhe bônus exclusivos! 🎁\n\nSeu link de convite:\n`{link}`",
        'btn_back': "⬅️ Voltar",
        'lang_select': "Olá! Escolha seu idioma preferido / Choose your language:",
    },
    'en': {
        'welcome': f"👋 **Welcome to the {BOT_NAME} universe!**\n\nWe're glad to have you here. Ready to start your mining journey and collect **Atlaschain Points (AP)**? 🚀",
        'main_menu': "🏠 **Main Menu**\n\nChoose an option below to manage your account and mining:",
        'btn_mining': "⛏️ MINING",
        'btn_invest': "📈 INVEST",
        'btn_ranking': "🏆 RANKING",
        'btn_referral': "👥 REFERRAL",
        'btn_profile': "👤 PROFILE",
        'btn_withdraw': "💰 WITHDRAW",
        'mining_status': "⛏️ **Mining Status**\n\nStatus: {status}\nCurrent Balance: `{balance:,.2f} AP` 💎\nTime Left: `{expiry}` ⏳",
        'active': "Active ✅",
        'inactive': "Inactive ❌",
        'invest_choice': "📈 **Investment Opportunities**\n\nSelect a pack below to boost your earnings:",
        'payment_method': "💳 **Payment Method**\n\nHow would you like to make your investment?",
        'crypto_pay': "💠 **Crypto Payment**\n\n📦 Pack: {pack}\n💰 Value: `{val:.2f} USDT`\n🌐 Network: BEP-20\n📥 Wallet: `{wallet}`\n\nPlease make the transfer and paste the transaction **HASH** below for verification.",
        'pix_pay': "📱 **PIX Payment**\n\n💰 Value: `R$ {val:.2f}`\n\nUse the 'Copy and Paste' code below in your banking app:\n\n`{qr}`",
        'withdraw_title': "💰 **Withdrawal Request**\n\n💵 Available Balance: `R$ {val:.2f}`\n📉 Minimum Required: `R$ {min:.2f}`\n\nYour financial success starts here! ✨",
        'withdraw_btn': "💸 Request Withdraw",
        'withdraw_blocked': "🚫 **Notice:** Your withdrawal function is temporarily suspended. Please contact support.",
        'withdraw_wait': "⏳ **Wait!** You made a withdrawal recently. To ensure system security, you must wait **48 hours** between requests.\n\nNext withdrawal available at: `{time}`",
        'profile_title': "👤 **Miner Profile**\n\n🆔 ID: `{id}`\n💎 Balance: `{bal:,.2f} AP`\n⚡ Rate: `{rate:,.2f} AP/h`\n\n📊 **History:**\n📈 Total Invested: `R$ {inv:.2f}`\n💸 Total Withdrawn: `R$ {wd:.2f}`",
        'referral_title': "👥 **Referral Program**\n\nInvite your friends and earn exclusive bonuses! 🎁\n\nYour referral link:\n`{link}`",
        'btn_back': "⬅️ Back",
        'lang_select': "Hello! Choose your preferred language:",
    }
}

# --- 1. DATABASE ---
Base = declarative_base()

class Config(Base):
    __tablename__ = 'configs'
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True)
    value = Column(String)

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    powercoin_balance = Column(Float, default=0.0)
    mining_rate_per_hour = Column(Float, default=0.0)
    last_mining_update = Column(DateTime, default=func.now())
    mining_expiry = Column(DateTime, nullable=True)
    last_withdrawal_time = Column(DateTime, nullable=True)
    referred_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    is_banned = Column(Boolean, default=False)
    is_mining_active = Column(Boolean, default=False)
    can_withdraw = Column(Boolean, default=True)
    language = Column(String, default='pt')
    
    withdrawals = relationship("WithdrawalRequest", back_populates="user", cascade="all, delete-orphan")
    purchases = relationship("PurchaseRequest", back_populates="user", cascade="all, delete-orphan")

class CryptoPack(Base):
    __tablename__ = 'crypto_packs'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    price_brl = Column(Float)

class PurchaseRequest(Base):
    __tablename__ = 'purchase_requests'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    pack_name = Column(String)
    amount_brl = Column(Float)
    payment_method = Column(String)
    transaction_hash = Column(String, nullable=True)
    kirvus_id = Column(String, nullable=True)
    status = Column(String, default='PENDING')
    is_manual_activation = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    user = relationship("User", back_populates="purchases")

class WithdrawalRequest(Base):
    __tablename__ = 'withdrawal_requests'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    amount_powercoin = Column(Float)
    amount_brl = Column(Float)
    wallet_address = Column(String)
    status = Column(String, default='PENDING')
    created_at = Column(DateTime, default=func.now())
    user = relationship("User", back_populates="withdrawals")

# --- 2. DATA MANAGEMENT ---
class DatabaseManager:
    def __init__(self, db_url="sqlite:///atlaschain.db"):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self) -> Session:
        return self.Session()

    def get_config(self, key, default):
        session = self.get_session()
        try:
            cfg = session.query(Config).filter_by(key=key).first()
            return cfg.value if cfg else default
        finally: session.close()

    def set_config(self, key, value):
        session = self.get_session()
        try:
            cfg = session.query(Config).filter_by(key=key).first()
            if cfg: cfg.value = str(value)
            else: session.add(Config(key=key, value=str(value)))
            session.commit()
        finally: session.close()

    def init_defaults(self):
        try:
            with self.engine.connect() as conn:
                cols_u = [row[1] for row in conn.execute(text("PRAGMA table_info(users)"))]
                if "language" not in cols_u: conn.execute(text("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'pt'"))
                if "mining_expiry" not in cols_u: conn.execute(text("ALTER TABLE users ADD COLUMN mining_expiry DATETIME"))
                if "last_withdrawal_time" not in cols_u: conn.execute(text("ALTER TABLE users ADD COLUMN last_withdrawal_time DATETIME"))
                conn.commit()
        except: pass

        session = self.get_session()
        try:
            if not session.query(CryptoPack).first():
                packs = [("Bronze", 30.0), ("Prata", 50.0), ("Ouro", 100.0), ("Diamante", 500.0)]
                for n, p in packs: session.add(CryptoPack(name=n, price_brl=p))
            
            configs = {"daily_percent": "6.66", "mining_days": "30", "min_withdraw": "40.0", "withdraw_days_hours": "Segunda a Sexta, 09:00 - 18:00", "withdraw_fee": "5", "referral_bonus_percent": "10", "referral_levels": "3"}
            for k, v in configs.items():
                if not session.query(Config).filter_by(key=k).first(): session.add(Config(key=k, value=v))
            session.commit()
        finally: session.close()

db_manager = DatabaseManager()
db_manager.init_defaults()
bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN, parse_mode="Markdown")

# --- 3. GAME LOGIC ---
class GameLogic:
    @staticmethod
    def update_balance(session: Session, user: User):
        if not user.is_mining_active:
            user.last_mining_update = datetime.now()
            session.commit()
            return
        
        now = datetime.now()
        if user.mining_expiry and now > user.mining_expiry:
            user.is_mining_active = False
            user.mining_rate_per_hour = 0.0
            session.commit()
            return

        diff_hours = (now - user.last_mining_update).total_seconds() / 3600.0
        user.powercoin_balance += max(0.0, user.mining_rate_per_hour * diff_hours)
        user.last_mining_update = now
        session.commit()

# --- 4. EXTERNAL INTEGRATIONS ---
class CryptoConverter:
    @staticmethod
    def get_usdt_price():
        try:
            response = requests.get("https://economia.awesomeapi.com.br/last/USDT-BRL")
            if response.status_code == 200: return float(response.json()['USDTBRL']['bid'])
        except: pass
        return 5.21

class KirvusPay:
    @staticmethod
    def create_pix_payment(amount_brl, identifier, user_name):
        headers = {"x-public-key": KIRVUS_CLIENT_ID, "x-secret-key": KIRVUS_CLIENT_SECRET, "Content-Type": "application/json"}
        payload = {"identifier": identifier, "amount": amount_brl, "client": {"name": user_name or "Cliente Atlaschain", "email": f"user_{identifier}@atlaschain.bot", "phone": "(11) 99999-9999", "document": "000.000.000-00"}}
        try:
            response = requests.post(f"{KIRVUS_BASE_URL}/gateway/pix/receive", json=payload, headers=headers)
            return response.json()
        except Exception as e:
            logger.error(f"Erro ao criar pagamento PIX: {e}")
            return None

    @staticmethod
    def send_pix_payout(amount_brl, pix_key):
        """Realiza o envio de PIX automático via KirvusPay."""
        headers = {
            "x-public-key": KIRVUS_CLIENT_ID,
            "x-secret-key": KIRVUS_CLIENT_SECRET,
            "Content-Type": "application/json"
        }
        
        # Determinar tipo de chave PIX automaticamente
        pix_type = "CPF"
        if "@" in pix_key: pix_type = "EMAIL"
        elif re.match(r"^\+?[0-9]{10,15}$", pix_key): pix_type = "PHONE"
        elif len(pix_key) > 20: pix_type = "EVP" # Chave aleatória
        elif len(pix_key) == 14: pix_type = "CNPJ"

        payload = {
            "amount": float(amount_brl),
            "pix_key": pix_key,
            "pix_key_type": pix_type,
            "webhook_url": "http://187.77.152.177:5001/webhook/kirvus"
        }
        
        logger.info(f"Iniciando Payout Kirvus: {payload}")
        
        try:
            # Endpoint corrigido para envio de PIX (Payout)
            response = requests.post(f"{KIRVUS_BASE_URL}/gateway/pix/payout", json=payload, headers=headers)
            res_json = response.json()
            logger.info(f"Resposta Payout Kirvus: {res_json}")
            return res_json
        except Exception as e:
            logger.error(f"Erro crítico no Payout Kirvus: {e}")
            return {"status": "error", "message": str(e)}

# --- 5. FLASK SERVER ---
app = Flask(__name__)
@app.route('/webhook/kirvus', methods=['POST'])
def kirvus_webhook():
    data = request.json
    logger.info(f"Webhook recebido da Kirvus: {data}")
    if not data: return jsonify({"status": "error"}), 400
    
    transaction = data.get("transaction", {})
    if transaction.get("status") == "COMPLETED":
        session = db_manager.get_session()
        try:
            req = session.query(PurchaseRequest).filter_by(kirvus_id=transaction.get("id")).first()
            if req and req.status != 'APPROVED': 
                approve_purchase(session, req)
        finally: session.close()
    
    return jsonify({"status": "ok"}), 200

def approve_purchase(session, req):
    req.status = 'APPROVED'
    u = session.query(User).get(req.user_id)
    
    total_to_mine = (req.amount_brl * POWERCOIN_PER_BRL) * 2
    u.mining_rate_per_hour = total_to_mine / 720.0 
    u.is_mining_active = True
    u.last_mining_update = datetime.now()
    u.mining_expiry = datetime.now() + timedelta(days=30)
    
    try:
        bonus_pct = float(db_manager.get_config("referral_bonus_percent", "10")) / 100.0
        levels = int(db_manager.get_config("referral_levels", "1"))
    except: bonus_pct, levels = 0.1, 1
    
    curr_ref = u.referred_by
    for lvl in range(1, levels + 1):
        if not curr_ref: break
        ref = session.query(User).filter_by(telegram_id=curr_ref).first()
        if ref:
            bonus = (req.amount_brl * POWERCOIN_PER_BRL) * (bonus_pct / lvl)
            ref.powercoin_balance += bonus
            try: bot.send_message(ref.telegram_id, f"🎁 **Bônus de Rede!**\n\nSeu indicado de Nível {lvl} realizou uma ativação e você recebeu `{bonus:,.0f} AP`! Continue crescendo sua rede! 🚀")
            except: pass
            curr_ref = ref.referred_by
        else: break
    session.commit()
    try: bot.send_message(u.telegram_id, "✨ **Sucesso!**\n\nSua mineração foi ativada com sucesso! Agora é só acompanhar seus ganhos em tempo real no menu de mineração. ⛏️💰")
    except: pass

def run_flask():
    app.run(host='0.0.0.0', port=5001)

# --- 6. KEYBOARDS ---
def get_main_keyboard(lang):
    t = TRANSLATIONS[lang]
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton(t['btn_mining'], callback_data="view_mining"))
    kb.row(types.InlineKeyboardButton(t['btn_invest'], callback_data="view_invest"))
    kb.row(types.InlineKeyboardButton(t['btn_ranking'], callback_data="view_ranking"), types.InlineKeyboardButton(t['btn_referral'], callback_data="view_referral"))
    kb.row(types.InlineKeyboardButton(t['btn_profile'], callback_data="view_profile"), types.InlineKeyboardButton(t['btn_withdraw'], callback_data="view_withdraw"))
    return kb

# --- 7. BOT HANDLERS ---
@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    session = db_manager.get_session()
    try:
        user = session.query(User).filter_by(telegram_id=uid).first()
        if not user:
            ref = None
            try:
                if len(message.text.split()) > 1: ref = int(message.text.split()[1])
            except: pass
            user = User(telegram_id=uid, username=message.from_user.username, full_name=message.from_user.full_name, referred_by=ref)
            session.add(user); session.commit()
        if user.is_banned: return bot.send_message(message.chat.id, "❌ **Acesso Negado.** Sua conta está banida.")
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🇧🇷 Português", callback_data="set_lang_pt"), types.InlineKeyboardButton("🇺🇸 English", callback_data="set_lang_en"))
        bot.send_message(message.chat.id, TRANSLATIONS['pt']['lang_select'], reply_markup=kb)
    finally: session.close()

# --- HANDLER DE ADMIN ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_") or call.data.startswith("admin_"))
def admin_callbacks(call):
    if call.from_user.id not in ADMIN_IDS: return bot.answer_callback_query(call.id, "Sem acesso.")
    bot.answer_callback_query(call.id)
    session = db_manager.get_session()
    try:
        if call.data == "adm_stats_active":
            total_invested = session.query(func.sum(PurchaseRequest.amount_brl)).filter(PurchaseRequest.status == 'APPROVED', PurchaseRequest.is_manual_activation == False).scalar() or 0.0
            total_withdrawn = session.query(func.sum(WithdrawalRequest.amount_brl)).filter(WithdrawalRequest.status == 'COMPLETED').scalar() or 0.0
            active_users = session.query(User).filter_by(is_mining_active=True).count()
            inactive_users = session.query(User).filter_by(is_mining_active=False).count()
            txt = (f"📊 **Estatísticas Gerais**\n\n💰 Total de Entradas: R$ {total_invested:.2f}\n💸 Total de Saques: R$ {total_withdrawn:.2f}\n\n🚀 Usuários Ativos: {active_users}\n😴 Usuários Inativos: {inactive_users}")
            bot.send_message(call.message.chat.id, txt)
        
        elif call.data == "adm_add_balance":
            msg = bot.send_message(call.message.chat.id, "💰 Digite o ID do usuário para adicionar saldo AP:")
            bot.register_next_step_handler(msg, add_balance_step1)

        elif call.data == "adm_lock_withdraw":
            msg = bot.send_message(call.message.chat.id, "🔒 Digite o ID do usuário para Travar/Destravar saque:")
            bot.register_next_step_handler(msg, lock_withdraw_user)
        
        elif call.data == "adm_activate_user":
            msg = bot.send_message(call.message.chat.id, "⚡ Digite o ID do usuário para Ativação:")
            bot.register_next_step_handler(msg, activate_user_step1)
        
        elif call.data == "adm_ban_user":
            msg = bot.send_message(call.message.chat.id, "ID para banir:")
            bot.register_next_step_handler(msg, ban_user)

        elif call.data.startswith("adm_cfg_"):
            key_map = {
                "adm_cfg_percent": ("daily_percent", "Porcentagem Diária (%)"),
                "adm_cfg_days": ("mining_days", "Dias de Duração"),
                "adm_cfg_min_wd": ("min_withdraw", "Mínimo de Saque (R$)"),
                "adm_cfg_wd_time": ("withdraw_days_hours", "Horários de Saque"),
                "adm_cfg_fee": ("withdraw_fee", "Taxa de Saque (%)"),
                "adm_cfg_referral": ("referral_bonus_percent", "Bônus de Indicação (%)")
            }
            if call.data in key_map:
                key, label = key_map[call.data]
                curr = db_manager.get_config(key, "N/A")
                msg = bot.send_message(call.message.chat.id, f"⚙️ **Configurar {label}**\nValor atual: `{curr}`\n\nDigite o novo valor:")
                bot.register_next_step_handler(msg, update_config_step, key, label)

        elif call.data.startswith("admin_approve_"):
            rid = int(call.data.split("_")[-1]); req = session.get(PurchaseRequest, rid)
            if req and req.status == 'PENDING_APPROVAL': 
                approve_purchase(session, req)
                bot.edit_message_text(f"{call.message.text}\n\n✅ **APROVADO**", call.message.chat.id, call.message.message_id)
        
        elif call.data.startswith("admin_reject_"):
            rid = int(call.data.split("_")[-1]); req = session.get(PurchaseRequest, rid)
            if req and req.status == 'PENDING_APPROVAL': 
                req.status = 'REJECTED'; session.commit()
                bot.edit_message_text(f"{call.message.text}\n\n❌ **REJEITADO**", call.message.chat.id, call.message.message_id)
        
        elif call.data.startswith("adm_wd_approve_"):
            rid = int(call.data.split("_")[-1]); req = session.get(WithdrawalRequest, rid)
            if req and req.status == 'PENDING':
                # Tentar Payout Automático
                payout_res = KirvusPay.send_pix_payout(req.amount_brl, req.wallet_address)
                
                # Se o status da resposta for sucesso ou contiver um ID de transação
                is_auto_success = payout_res and (payout_res.get("status") == "success" or "transactionId" in payout_res or payout_res.get("success") == True)
                
                status_text = "✅ **PAGO (AUTO)**" if is_auto_success else "✅ **PAGO (MANUAL)**"
                if not is_auto_success:
                    error_msg = payout_res.get("message") or payout_res.get("error") or "Erro desconhecido na API"
                    bot.send_message(call.message.chat.id, f"⚠️ **Aviso de Payout:** O pagamento automático falhou.\nMotivo: `{error_msg}`\n\nO status foi marcado como pago, mas verifique manualmente.")
                
                req.status = 'COMPLETED'
                session.commit()
                bot.edit_message_text(f"{call.message.text}\n\n{status_text}", call.message.chat.id, call.message.message_id)
                try:
                    bot.send_message(req.user_id, "🌟 **Ótimas notícias!** Seu saque foi processado e enviado para sua conta PIX. Verifique seu extrato! 💸✨")
                except Exception as e:
                    logger.error(f"Erro ao notificar usuário {req.user_id}: {e}")
        
        elif call.data.startswith("adm_wd_reject_"):
            rid = int(call.data.split("_")[-1]); req = session.get(WithdrawalRequest, rid)
            if req and req.status == 'PENDING': 
                u = session.get(User, req.user_id)
                u.powercoin_balance += req.amount_powercoin
                req.status = 'REJECTED'
                session.commit()
                bot.edit_message_text(f"{call.message.text}\n\n❌ **REJEITADO**", call.message.chat.id, call.message.message_id)
    finally: session.close()

# Funções auxiliares Admin
def add_balance_step1(m):
    try:
        tid = int(m.text.strip())
        session = db_manager.get_session()
        u = session.query(User).filter_by(telegram_id=tid).first()
        session.close()
        if u:
            bot.register_next_step_handler(bot.send_message(m.chat.id, f"Quanto de saldo AP adicionar para {tid}?"), add_balance_step2, tid)
        else: bot.reply_to(m, "❌ Usuário não encontrado.")
    except: bot.reply_to(m, "❌ ID inválido.")

def add_balance_step2(m, tid):
    try:
        val = float(m.text.strip().replace(',', '.'))
        session = db_manager.get_session()
        u = session.query(User).filter_by(telegram_id=tid).first()
        if u:
            u.powercoin_balance += val
            session.commit()
            bot.reply_to(m, f"✅ Adicionado {val:,.2f} AP ao saldo do ID {tid}!")
            try: bot.send_message(tid, f"💰 **Saldo Recebido!**\n\nO administrador adicionou `{val:,.2f} AP` ao seu saldo. Aproveite! ✨")
            except: pass
        session.close()
    except: bot.reply_to(m, "❌ Valor inválido.")

def update_config_step(m, key, label):
    db_manager.set_config(key, m.text.strip())
    bot.reply_to(m, f"✅ {label} atualizado para: `{m.text.strip()}`")

def lock_withdraw_user(m):
    try:
        session = db_manager.get_session(); u = session.query(User).filter_by(telegram_id=int(m.text.strip())).first()
        if u: u.can_withdraw = not u.can_withdraw; session.commit(); bot.reply_to(m, f"✅ Saque do ID {u.telegram_id}: {'BLOQUEADO' if not u.can_withdraw else 'LIBERADO'}")
        else: bot.reply_to(m, "❌ Não encontrado.")
        session.close()
    except: bot.reply_to(m, "❌ ID inválido.")

def activate_user_step1(m):
    try:
        tid = int(m.text.strip()); session = db_manager.get_session(); u = session.query(User).filter_by(telegram_id=tid).first(); session.close()
        if u: bot.register_next_step_handler(bot.send_message(m.chat.id, f"Valor R$ para ID {tid}:"), activate_user_step2, tid)
        else: bot.reply_to(m, "❌ Não encontrado.")
    except: bot.reply_to(m, "❌ ID inválido.")

def activate_user_step2(m, tid):
    try:
        val = float(m.text.strip().replace(',', '.')); session = db_manager.get_session(); u = session.query(User).filter_by(telegram_id=tid).first()
        if u:
            session.add(PurchaseRequest(user_id=u.id, pack_name="Ativação Admin", amount_brl=val, payment_method='ADMIN', status='APPROVED', is_manual_activation=True))
            total_to_mine = (val * POWERCOIN_PER_BRL) * 2
            u.mining_rate_per_hour = total_to_mine / 720.0
            u.is_mining_active = True
            u.last_mining_update = datetime.now()
            u.mining_expiry = datetime.now() + timedelta(days=30)
            session.commit()
            bot.reply_to(m, f"✅ Ativado com R$ {val:.2f}!")
            try: bot.send_message(tid, f"⚡ **Ativação Realizada!**\n\nSua mineração foi ativada pelo administrador com o valor de `R$ {val:.2f}`. Boas colheitas! ⛏️💎")
            except: pass
        session.close()
    except: bot.reply_to(m, "❌ Valor inválido.")

def ban_user(m):
    try:
        session = db_manager.get_session(); u = session.query(User).filter_by(telegram_id=int(m.text.strip())).first()
        if u: u.is_banned = not u.is_banned; session.commit(); bot.reply_to(m, f"✅ Status: {'Banido' if u.is_banned else 'Ativo'}")
        else: bot.reply_to(m, "❌ Não encontrado.")
        session.close()
    except: bot.reply_to(m, "❌ ID inválido.")

# --- HANDLER DE USUÁRIO ---
@bot.callback_query_handler(func=lambda call: True)
def user_callbacks(call):
    uid = call.from_user.id
    session = db_manager.get_session()
    try:
        user = session.query(User).filter_by(telegram_id=uid).first()
        if not user or user.is_banned: return bot.answer_callback_query(call.id, "Acesso negado.")
        
        if call.data.startswith("set_lang_"):
            lang = call.data.split("_")[-1]
            user.language = lang; session.commit(); bot.answer_callback_query(call.id)
            t = TRANSLATIONS[lang]
            if WELCOME_IMAGE_URL: bot.send_photo(call.message.chat.id, WELCOME_IMAGE_URL, caption=t['welcome'], reply_markup=get_main_keyboard(lang))
            else: bot.send_message(call.message.chat.id, t['welcome'], reply_markup=get_main_keyboard(lang))
            return bot.delete_message(call.message.chat.id, call.message.message_id)

        lang = user.language
        t = TRANSLATIONS[lang]
        
        def edit(txt, kb=None):
            try:
                if call.message.photo:
                    bot.send_message(call.message.chat.id, txt, reply_markup=kb, parse_mode="Markdown")
                    bot.delete_message(call.message.chat.id, call.message.message_id)
                else: bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, reply_markup=kb, parse_mode="Markdown")
            except: bot.send_message(call.message.chat.id, txt, reply_markup=kb, parse_mode="Markdown")

        if call.data == "main_menu":
            if WELCOME_IMAGE_URL: bot.send_photo(call.message.chat.id, WELCOME_IMAGE_URL, caption=t['main_menu'], reply_markup=get_main_keyboard(lang))
            else: edit(t['main_menu'], get_main_keyboard(lang))

        elif call.data == "view_mining":
            GameLogic.update_balance(session, user)
            expiry_str = user.mining_expiry.strftime("%d/%m %H:%M") if user.mining_expiry else "--"
            edit(t['mining_status'].format(status=t['active'] if user.is_mining_active else t['inactive'], balance=user.powercoin_balance, expiry=expiry_str), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu")]]))

        elif call.data == "view_invest":
            packs = session.query(CryptoPack).all(); kb = types.InlineKeyboardMarkup()
            for p in packs: kb.add(types.InlineKeyboardButton(f"📦 {p.name} - R$ {p.price_brl:.2f}", callback_data=f"buy_pack_{p.id}"))
            kb.add(types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu"))
            edit(t['invest_choice'], kb)

        elif call.data.startswith("buy_pack_"):
            pid = int(call.data.split("_")[-1]); kb = types.InlineKeyboardMarkup([[types.InlineKeyboardButton("💠 Crypto", callback_data=f"pay_crypto_{pid}"), types.InlineKeyboardButton("📱 PIX", callback_data=f"pay_pix_{pid}")], [types.InlineKeyboardButton(t['btn_back'], callback_data="view_invest")]])
            edit(t['payment_method'], kb)

        elif call.data.startswith("pay_crypto_"):
            pack = session.get(CryptoPack, int(call.data.split("_")[-1])); req = PurchaseRequest(user_id=user.id, pack_name=pack.name, amount_brl=pack.price_brl, payment_method='CRYPTO'); session.add(req); session.commit()
            val_usdt = pack.price_brl / CryptoConverter.get_usdt_price()
            edit(t['crypto_pay'].format(pack=pack.name, val=val_usdt, wallet=OFFICIAL_WALLET), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="view_invest")]]))
            bot.register_next_step_handler(call.message, hash_submit, req.id, lang)

        elif call.data.startswith("pay_pix_"):
            pack = session.get(CryptoPack, int(call.data.split("_")[-1])); res = KirvusPay.create_pix_payment(pack.price_brl, f"U{user.id}P{pack.id}", user.full_name)
            qr = res.get("data", {}).get("qrcode") or res.get("pix", {}).get("code") if res else None
            if qr:
                session.add(PurchaseRequest(user_id=user.id, pack_name=pack.name, amount_brl=pack.price_brl, payment_method='PIX', kirvus_id=str(res.get("data", {}).get("id") or res.get("transactionId")))); session.commit()
                edit(t['pix_pay'].format(val=pack.price_brl, qr=qr), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="view_invest")]]))
            else: bot.answer_callback_query(call.id, "❌ Erro ao gerar PIX. Tente novamente.", show_alert=True)

        elif call.data == "view_withdraw":
            if not user.can_withdraw: return bot.answer_callback_query(call.id, t['withdraw_blocked'], show_alert=True)
            
            if user.last_withdrawal_time:
                diff = datetime.now() - user.last_withdrawal_time
                if diff < timedelta(hours=48):
                    remaining = timedelta(hours=48) - diff
                    hours, remainder = divmod(remaining.seconds, 3600)
                    minutes, _ = divmod(remainder, 60)
                    time_str = f"{remaining.days}d {hours}h {minutes}m"
                    return edit(t['withdraw_wait'].format(time=time_str), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu")]]))

            min_wd = float(db_manager.get_config("min_withdraw", "40.0"))
            kb = types.InlineKeyboardMarkup()
            if user.powercoin_balance >= (min_wd * POWERCOIN_PER_BRL): kb.add(types.InlineKeyboardButton(t['withdraw_btn'], callback_data="req_wd"))
            kb.add(types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu"))
            edit(t['withdraw_title'].format(val=user.powercoin_balance/POWERCOIN_PER_BRL, min=min_wd), kb)

        elif call.data == "req_wd":
            if not user.can_withdraw: return bot.answer_callback_query(call.id, "🚫", show_alert=True)
            bot.register_next_step_handler(bot.send_message(call.message.chat.id, "🏦 **Chave PIX:**\n\nPor favor, informe sua chave PIX para receber o pagamento:"), wd_step, user.id, lang)

        elif call.data == "view_profile":
            inv = sum([p.amount_brl for p in user.purchases if p.status == 'APPROVED'])
            wd = sum([w.amount_brl for w in user.withdrawals if w.status == 'COMPLETED'])
            edit(t['profile_title'].format(id=user.telegram_id, bal=user.powercoin_balance, rate=user.mining_rate_per_hour, inv=inv, wd=wd), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu")]]))

        elif call.data == "view_referral":
            edit(t['referral_title'].format(link=f"https://t.me/{(bot.get_me()).username}?start={user.telegram_id}"), types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu")]]))

        elif call.data == "view_ranking":
            top = session.query(User).order_by(User.powercoin_balance.desc()).limit(10).all()
            txt = "🏆 **Ranking de Mineradores**\n\n" + "\n".join([f"{i}. {u.username or u.full_name or 'Usuário'} - `{u.powercoin_balance:,.0f} AP`" for i, u in enumerate(top, 1)])
            edit(txt, types.InlineKeyboardMarkup([[types.InlineKeyboardButton(t['btn_back'], callback_data="main_menu")]]))

    finally: session.close()

# Handlers de input
def hash_submit(m, rid, lang):
    t = TRANSLATIONS[lang]
    if not re.match(r"^0x[a-fA-F0-9]{64}$", m.text): 
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🔄 Tentar Novamente", callback_data="view_invest"))
        kb.add(types.InlineKeyboardButton("🏠 Menu Principal", callback_data="main_menu"))
        bot.reply_to(m, "❌ **Hash Inválida!**\n\nO formato da hash enviada não é reconhecido. Por favor, tente realizar o investimento novamente selecionando o pacote no menu abaixo. 🔄", reply_markup=kb)
        return
    
    session = db_manager.get_session(); req = session.get(PurchaseRequest, rid)
    if req:
        req.transaction_hash = m.text; req.status = 'PENDING_APPROVAL'; session.commit()
        bot.reply_to(m, "✅ **Hash Enviada!**\n\nSua transação foi enviada para análise da nossa equipe. Assim que confirmada, sua mineração será ativada automaticamente! ✨")
        [bot.send_message(aid, f"💎 **Novo Depósito Crypto!**\n\n👤 Usuário: @{m.from_user.username}\n🆔 ID: `{m.from_user.id}`\n🔗 Hash: `{m.text}`", reply_markup=types.InlineKeyboardMarkup([[types.InlineKeyboardButton("✅ Aprovar", callback_data=f"admin_approve_{req.id}"), types.InlineKeyboardButton("❌ Rejeitar", callback_data=f"admin_reject_{req.id}")]])) for aid in ADMIN_IDS]
    session.close()

def wd_step(m, uid, lang):
    t = TRANSLATIONS[lang]
    session = db_manager.get_session(); user = session.get(User, uid)
    if not user.can_withdraw: session.close(); return bot.reply_to(m, t['withdraw_blocked'])
    
    if user.last_withdrawal_time:
        if datetime.now() - user.last_withdrawal_time < timedelta(hours=48):
            session.close()
            return bot.reply_to(m, "❌ **Ação Negada.** Você deve aguardar 48h entre os saques.")

    val_ap = user.powercoin_balance; min_wd = float(db_manager.get_config("min_withdraw", "40.0"))
    if (val_ap / POWERCOIN_PER_BRL) < min_wd: session.close(); return bot.reply_to(m, "❌ **Saldo Insuficiente!**\n\nVocê ainda não atingiu o valor mínimo para realizar saques. Continue minerando! ⛏️🚀")
    
    val_liq = (val_ap / POWERCOIN_PER_BRL) * (1 - (float(db_manager.get_config("withdraw_fee", "5")) / 100.0))
    req = WithdrawalRequest(user_id=user.id, amount_powercoin=val_ap, amount_brl=val_liq, wallet_address=m.text)
    user.powercoin_balance = 0
    user.last_withdrawal_time = datetime.now()
    session.add(req); session.commit()
    
    bot.reply_to(m, "✅ **Solicitação Recebida!**\n\nSeu pedido de saque foi encaminhado e será processado em breve. Você receberá uma notificação assim que for pago! 💸✨")
    [bot.send_message(aid, f"💰 **Novo Saque Solicitado!**\n\n💵 Valor: `R$ {val_liq:.2f}`\n🔑 Pix: `{m.text}`", reply_markup=types.InlineKeyboardMarkup([[types.InlineKeyboardButton("✅ Aprovar (Auto)", callback_data=f"adm_wd_approve_{req.id}"), types.InlineKeyboardButton("❌ Rejeitar", callback_data=f"adm_wd_reject_{req.id}")]])) for aid in ADMIN_IDS]
    session.close()

@bot.message_handler(commands=['admin'])
def admin_menu(message):
    if message.from_user.id not in ADMIN_IDS: return
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("📊 Estatísticas & Ativos", callback_data="adm_stats_active"),
        types.InlineKeyboardButton("💰 ADC Saldo (AP)", callback_data="adm_add_balance"),
        types.InlineKeyboardButton("🔒 Travar/Destravar Saque ID", callback_data="adm_lock_withdraw"),
        types.InlineKeyboardButton("⚡ Ativar ID", callback_data="adm_activate_user"),
        types.InlineKeyboardButton("📊 % Diária", callback_data="adm_cfg_percent"),
        types.InlineKeyboardButton("📅 Dias Duração", callback_data="adm_cfg_days"),
        types.InlineKeyboardButton("💰 Mínimo Saque", callback_data="adm_cfg_min_wd"),
        types.InlineKeyboardButton("⏰ Horários Saque", callback_data="adm_cfg_wd_time"),
        types.InlineKeyboardButton("💸 Taxa Saque", callback_data="adm_cfg_fee"),
        types.InlineKeyboardButton("👥 Bônus Rede", callback_data="adm_cfg_referral"),
        types.InlineKeyboardButton("🚫 Banir Usuário", callback_data="adm_ban_user")
    )
    bot.send_message(message.chat.id, "🛠️ **Painel de Controle Administrativo**\n\nGerencie o sistema com as ferramentas abaixo:", reply_markup=kb)

def start_bot():
    while True:
        try: logger.info("Bot Atlaschain rodando..."); bot.polling(none_stop=True, interval=0, timeout=20)
        except Exception as e: logger.error(f"Erro no polling: {e}"); time.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    start_bot()
