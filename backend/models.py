from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()

# Imagens chegam do front como texto base64. No PostgreSQL, TEXT não tem
# limite prático de tamanho (o limite de upload é controlado na API).
ImageText = db.Text

# Dinheiro com 2 casas decimais exatas. Float causa erros de arredondamento
# (ex.: 0.1 + 0.2 = 0.30000000000000004), inaceitável para valores em reais.
Money = db.Numeric(12, 2)


def money(value) -> float:
    """Converte Decimal do banco em número para o JSON da API."""
    return float(value) if value is not None else 0.0


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    # Vazio nas contas criadas pelo "Entrar com Google" (sem senha no SETHO).
    password_hash = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(20), nullable=False, default="user")
    city = db.Column(db.String(100), nullable=False)
    # Endereço e contato. Opcionais no banco porque contas antigas não têm;
    # o cadastro novo exige os três (ver routes/auth_routes.py).
    state = db.Column(db.String(2), nullable=True)   # sigla: "PB"
    cep = db.Column(db.String(8), nullable=True)     # só números: "58055000"
    phone = db.Column(db.String(11), nullable=True)  # WhatsApp com DDD, só números
    # CPF da conta de voluntário: só números, único. Fica vazio nas contas de
    # ONG e nas contas criadas antes desta regra. Dado pessoal (LGPD): nunca
    # sai pela API completo, só mascarado em to_dict().
    cpf = db.Column(db.String(11), unique=True, nullable=True)
    photo = db.Column(ImageText, nullable=True)
    notifications_enabled = db.Column(db.Boolean, default=True)
    # Incrementado ao trocar a senha ou excluir a conta: todo JWT emitido
    # antes disso deixa de valer (o número vai dentro do token).
    token_version = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    # Selo "Apoiador SETHO": a conta (usuário ou ONG) doou para a manutenção
    # da plataforma (campanha no Apoia.se). Marcado só pela equipe, com o
    # comando "flask --app app apoiador <email>"; ninguém altera pela API.
    supporter = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    # Equipe SETHO: pode aprovar pedidos de selo e dar/tirar o selo de qualquer
    # conta pela "Área da equipe". Só muda pelo comando `flask --app app admin`.
    is_admin = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    # Conta Google ligada a esta conta ("sub" do Google: não muda, mesmo se a
    # pessoa trocar o e-mail do Google). Ver google_login.py.
    google_sub = db.Column(db.String(255), unique=True, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False  # conta só com Google: não entra por senha
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "city": self.city,
            "state": self.state,
            "cep": self.cep,
            "phone": self.phone,
            "photo": self.photo,
            "notifications": self.notifications_enabled,
            "supporter": bool(self.supporter),
            "isAdmin": bool(self.is_admin),
            "hasPassword": bool(self.password_hash),
            "google": bool(self.google_sub),
            # Só os 5 últimos números aparecem: "***.***.247-25".
            "cpfMascarado": f"***.***.{self.cpf[6:9]}-{self.cpf[9:]}" if self.cpf else None,
        }
        org = Organization.query.filter_by(user_id=self.id).first()
        if org:
            data["org"] = org.id
        return data


class Organization(db.Model):
    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    district = db.Column(db.String(100), nullable=True)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    mission = db.Column(db.Text, nullable=True)
    history = db.Column(db.Text, nullable=True)
    # "Principais necessidades": texto livre, normalmente um item por linha.
    main_needs = db.Column(db.Text, nullable=True)
    image_url = db.Column(ImageText, nullable=True, default="/setho.jpeg")
    cover = db.Column(ImageText, nullable=True)
    # CNPJ: só números e único (dois cadastros não podem usar o mesmo).
    cnpj = db.Column(db.String(20), unique=True, nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    state = db.Column(db.String(50), nullable=True)
    cep = db.Column(db.String(8), nullable=True)  # só números
    # Chave Pix da ONG, já padronizada (validacao.chave_pix). As doações vão
    # direto para a conta dela: o SETHO não recebe nem movimenta o dinheiro.
    pix_key = db.Column(db.String(77), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Preenchido quando a conta da ONG é excluída: a ONG some do catálogo, mas
    # o histórico de quem doou continua consistente.
    deactivated_at = db.Column(db.DateTime, nullable=True)

    needs = db.relationship("Need", backref="organization", cascade="all, delete-orphan", lazy=True)
    projects = db.relationship("Project", backref="organization", cascade="all, delete-orphan", lazy=True)
    opportunities = db.relationship(
        "Opportunity", backref="organization", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "city": self.city,
            "district": self.district,
            "category": self.category,
            "description": self.description,
            "mission": self.mission,
            "history": self.history,
            "mainNeeds": self.main_needs,
            "image": self.image_url,
            "cover": self.cover,
            "cnpj": self.cnpj,
            "phone": self.phone,
            "address": self.address,
            "state": self.state,
            "cep": self.cep,
            "pixKey": self.pix_key,
            # O selo é da conta dona da ONG (ver User.supporter).
            "supporter": bool(owner.supporter) if (owner := db.session.get(User, self.user_id)) else False,
        }


class Need(db.Model):
    __tablename__ = "needs"

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    goal = db.Column(Money, nullable=False)
    raised = db.Column(Money, nullable=False, default=0, server_default="0")
    deadline = db.Column(db.String(20), nullable=True)
    category = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default="Ativo")
    image_url = db.Column(ImageText, nullable=True, default="/setho.jpeg")

    def to_dict(self):
        return {
            "id": self.id,
            "org": self.org_id,
            "org_id": self.org_id,
            "title": self.title,
            "description": self.description,
            "goal": money(self.goal),
            "raised": money(self.raised),
            "deadline": self.deadline,
            "category": self.category,
            "status": self.status,
            "image": self.image_url,
        }


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    objective = db.Column(db.Text, nullable=True)
    audience = db.Column(db.String(150), nullable=True)
    goal = db.Column(Money, nullable=False)
    raised = db.Column(Money, nullable=False, default=0, server_default="0")
    deadline = db.Column(db.String(20), nullable=True)
    status = db.Column(db.String(20), default="Ativo")
    image_url = db.Column(ImageText, nullable=True, default="/setho.jpeg")

    def to_dict(self):
        return {
            "id": self.id,
            "org": self.org_id,
            "org_id": self.org_id,
            "title": self.title,
            "description": self.description,
            "objective": self.objective,
            "audience": self.audience,
            "goal": money(self.goal),
            "raised": money(self.raised),
            "deadline": self.deadline,
            "status": self.status,
            "image": self.image_url,
        }


class Opportunity(db.Model):
    __tablename__ = "opportunities"

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.String(20), nullable=False)  # data de início
    # Data de término estimada (RN03). Vagas antigas, de antes deste campo,
    # recebem a própria data de início (ver a migração a3c5e7f9b1d2).
    end_date = db.Column(db.String(20), nullable=True)
    time = db.Column(db.String(10), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    slots = db.Column(db.Integer, nullable=False)
    requirements = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="Ativo")

    registrations = db.relationship(
        "Registration", backref="opportunity", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "org": self.org_id,
            "org_id": self.org_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "date": self.date,
            "endDate": self.end_date or self.date,
            "time": self.time,
            "location": self.location,
            "slots": self.slots,
            "requirements": self.requirements,
            "status": self.status,
            "available_slots": self.slots - len(self.registrations),
        }


class Registration(db.Model):
    __tablename__ = "registrations"
    __table_args__ = (
        db.UniqueConstraint("user_id", "opportunity_id", name="uq_user_opportunity"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    opportunity_id = db.Column(db.Integer, db.ForeignKey("opportunities.id"), nullable=False)
    status = db.Column(db.String(20), default="Inscrito")
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")

    def to_dict(self):
        date_text = self.registered_at.strftime("%d/%m/%Y") if self.registered_at else None
        return {
            "id": self.id,
            "user": self.user_id,
            "name": self.user.name if self.user else "",
            "supporter": bool(self.user.supporter) if self.user else False,
            # O WhatsApp do voluntário só aparece para a ONG da vaga (rota /api/ong/registrations).
            "phone": self.user.phone if self.user else None,
            "opportunity": self.opportunity_id,
            "org": self.opportunity.org_id if self.opportunity else None,
            "date": date_text,
            "status": self.status,
        }


# Situação de uma doação. Pix de verdade (ONG com chave Pix) começa
# "pendente" e só soma na meta quando a ONG confirma que o dinheiro chegou.
# Pix de demonstração já nasce "confirmada".
DOACAO_PENDENTE = "pendente"
DOACAO_CONFIRMADA = "confirmada"
DOACAO_NAO_RECEBIDA = "nao_recebida"


class Donation(db.Model):
    __tablename__ = "donations"

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)
    # Fica NULL quando quem doou exclui a conta: a doação continua contando
    # para a ONG, mas sem identificar a pessoa (anonimização, LGPD).
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    amount = db.Column(Money, nullable=False)
    target_id = db.Column(db.Integer, nullable=True)
    target_kind = db.Column(db.String(20), nullable=True)
    target_title = db.Column(db.String(150), nullable=True)
    status = db.Column(
        db.String(20), nullable=False, default=DOACAO_CONFIRMADA, server_default=DOACAO_CONFIRMADA
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, com_doador=False):
        dados = {
            "id": self.id,
            "org": self.org_id,
            "user": self.user_id,
            "amount": money(self.amount),
            "target": self.target_id,
            "targetTitle": self.target_title,
            "status": self.status,
            "date": self.created_at.strftime("%d/%m/%Y") if self.created_at else None,
        }
        # Só a ONG que recebeu vê o nome de quem doou: é com ele que ela
        # procura o Pix no extrato do banco antes de confirmar.
        if com_doador:
            doador = db.session.get(User, self.user_id) if self.user_id else None
            dados["donorName"] = doador.name if doador else "Conta excluída"
        return dados


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(255), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=True)
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "read": self.read,
            "date": self.created_at.strftime("%d/%m/%Y") if self.created_at else None,
            "user_id": self.user_id,
            "org_id": self.org_id,
        }


class Favorite(db.Model):
    __tablename__ = "favorites"
    __table_args__ = (db.UniqueConstraint("user_id", "org_id", name="uq_user_favorite_org"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    org_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)


# Pedido do selo "Apoiador SETHO": a pessoa diz que apoiou no Apoia.se e
# informa o e-mail usado lá; a equipe confere e aprova ou recusa.
PEDIDO_PENDENTE = "pendente"
PEDIDO_APROVADO = "aprovado"
PEDIDO_RECUSADO = "recusado"


class SupporterRequest(db.Model):
    __tablename__ = "supporter_requests"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # E-mail usado no Apoia.se (pode ser diferente do e-mail de login).
    apoia_email = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=PEDIDO_PENDENTE, server_default=PEDIDO_PENDENTE)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User")

    def to_dict(self, para_equipe=False):
        dados = {
            "id": self.id,
            "apoiaEmail": self.apoia_email,
            "status": self.status,
            "date": self.created_at.strftime("%d/%m/%Y") if self.created_at else None,
        }
        if para_equipe and self.user:
            org = Organization.query.filter_by(user_id=self.user.id).first()
            dados["account"] = {
                "id": self.user.id,
                "name": org.name if org else self.user.name,
                "email": self.user.email,
                "role": self.user.role,
                "supporter": bool(self.user.supporter),
            }
        return dados


class PasswordResetToken(db.Model):
    """Pedido de recuperação de senha.

    Guardamos só o hash SHA-256 do código enviado por e-mail: quem tiver
    acesso ao banco não consegue usar o link. Cada código vale uma vez e expira.
    """

    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    # Códigos errados digitados; ao chegar no limite o código é anulado.
    attempts = db.Column(db.Integer, nullable=False, default=0, server_default="0")


def add_notification(text, user_id=None, org_id=None):
    if user_id:
        user = db.session.get(User, user_id)
        if user and user.notifications_enabled is False:
            return
    db.session.add(Notification(text=text, user_id=user_id, org_id=org_id))
