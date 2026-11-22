"""Popula o banco com contas e dados de demonstração do SETHO.

Como usar (com o venv ativado, dentro da pasta backend):
    flask --app app db upgrade   # cria/atualiza as tabelas (migrações)
    python seed.py

O script é idempotente: pode rodar quantas vezes quiser. Se uma conta ou
cadastro já existir, ele é mantido e nada é duplicado.

Contas criadas (senha 123456):
    usuario@setho.com  -> pessoa usuária (doa e se voluntaria)
    ong@setho.com      -> ONG "Instituto Raízes do Amanhã"
    As duas contas acima têm o selo "Apoiador SETHO", para demonstração.
    + duas ONGs extras para o catálogo ficar mais rico
"""

from datetime import date, timedelta

from app import app
from models import Need, Opportunity, Organization, Project, User, db

SENHA_DEMO = "123456"
# Contas de demonstração que exibem o selo "Apoiador SETHO".
APOIADORES_DEMO = {"usuario@setho.com", "ong@setho.com"}


def em_dias(n: int) -> str:
    """Datas sempre no futuro, para as vagas e prazos nunca 'vencerem'."""
    return (date.today() + timedelta(days=n)).isoformat()


ONGS = [
    {
        "conta": {"name": "Ana Souza", "email": "ong@setho.com", "city": "João Pessoa", "state": "PB", "cep": "58055000", "phone": "83999990001"},
        "org": {
            "name": "Instituto Raízes do Amanhã",
            "city": "João Pessoa",
            "district": "Mangabeira",
            "state": "PB",
            "category": "Educação",
            "description": "Reforço escolar, leitura e oficinas de tecnologia para crianças e adolescentes da comunidade.",
            "mission": "Garantir que toda criança do bairro tenha acesso a uma educação de qualidade e a novas oportunidades.",
            "history": "Fundado em 2015 por professoras voluntárias, hoje atende mais de 120 estudantes por semana.",
            "main_needs": "- Material escolar para 80 estudantes\n- Voluntários para o reforço de matemática\n- Computadores para o laboratório",
            "cnpj": "12345678000195",
            "phone": "83999990001",
            "cep": "58055000",
            "address": "Rua das Acácias, 120",
        },
        "needs": [
            {"title": "Kits escolares para 2027", "description": "Cadernos, lápis, mochilas e livros para 80 estudantes.", "goal": 4000, "raised": 1350, "category": "Educação", "deadline": em_dias(60)},
            {"title": "Lanche das oficinas", "description": "Alimentação para as oficinas de contraturno durante três meses.", "goal": 1800, "raised": 1500, "category": "Crianças", "deadline": em_dias(30)},
        ],
        "projects": [
            {"title": "Laboratório de Informática Comunitário", "description": "Montar uma sala com 10 computadores para aulas de programação e inclusão digital.", "objective": "Ensinar lógica de programação e uso seguro da internet para 60 jovens por semestre.", "audience": "Jovens de 12 a 17 anos", "goal": 15000, "raised": 6200, "deadline": em_dias(120)},
        ],
        "opportunities": [
            {"title": "Monitor de reforço escolar", "description": "Ajude crianças do ensino fundamental com leitura e matemática.", "category": "Educação", "date": em_dias(7), "end_date": em_dias(7), "time": "14:00", "location": "Sede do Instituto, Mangabeira", "slots": 6, "requirements": "Maior de 16 anos. Paciência com crianças. Disponibilidade de 2 horas"},
            {"title": "Oficina de programação para iniciantes", "description": "Apoie a turma de introdução à programação com Scratch.", "category": "Educação", "date": em_dias(14), "end_date": em_dias(14), "time": "09:00", "location": "Laboratório do Instituto", "slots": 3, "requirements": "Conhecimento básico de programação. Gostar de ensinar"},
        ],
    },
    {
        "conta": {"name": "Carlos Lima", "email": "patas@setho.com", "city": "João Pessoa", "state": "PB", "cep": "58038000", "phone": "83999990002"},
        "org": {
            "name": "Patas Solidárias",
            "city": "João Pessoa",
            "district": "Bessa",
            "state": "PB",
            "category": "Animais",
            "description": "Resgate, castração e adoção responsável de cães e gatos em situação de rua.",
            "mission": "Reduzir o abandono animal com resgate, cuidado veterinário e adoção consciente.",
            "history": "Grupo de vizinhos que se organizou em 2018 e hoje mantém um abrigo com 40 animais.",
            "main_needs": "- Ração e medicamentos para 40 animais\n- Lares temporários\n- Voluntários para as feiras de adoção",
            "cnpj": "23456789000195",
            "phone": "83999990002",
            "cep": "58038000",
            "address": "Av. Oceano Atlântico, 900",
        },
        "needs": [
            {"title": "Ração para o abrigo", "description": "Ração para 40 animais durante dois meses.", "goal": 2500, "raised": 700, "category": "Animais", "deadline": em_dias(45)},
        ],
        "projects": [
            {"title": "Mutirão de castração", "description": "Castração gratuita de 100 animais de famílias de baixa renda.", "objective": "Controlar a população de animais de rua de forma ética.", "audience": "Famílias de baixa renda do Bessa", "goal": 9000, "raised": 2100, "deadline": em_dias(90)},
        ],
        "opportunities": [
            {"title": "Feira de adoção", "description": "Ajude na organização e no atendimento das famílias na feira de adoção.", "category": "Animais", "date": em_dias(10), "end_date": em_dias(10), "time": "08:00", "location": "Praça do Bessa", "slots": 8, "requirements": "Gostar de animais. Boa comunicação"},
        ],
    },
    {
        "conta": {"name": "Marta Alves", "email": "viver@setho.com", "city": "Campina Grande", "state": "PB", "cep": "58400000", "phone": "83999990003"},
        "org": {
            "name": "Viver Bem Idosos",
            "city": "Campina Grande",
            "district": "Centro",
            "state": "PB",
            "category": "Idosos",
            "description": "Convivência, atividades físicas e acompanhamento de saúde para pessoas idosas.",
            "mission": "Promover um envelhecimento ativo, saudável e com companhia.",
            "history": "Nasceu em 2012 em uma paróquia do Centro e atende 70 idosos semanalmente.",
            "main_needs": "- Fraldas geriátricas e itens de higiene\n- Voluntários para as oficinas de memória\n- Transporte para consultas médicas",
            "cnpj": "34567890000130",
            "phone": "83999990003",
            "cep": "58400000",
            "address": "Rua Maciel Pinheiro, 45",
        },
        "needs": [
            {"title": "Fraldas geriátricas", "description": "Fraldas para idosos acamados acompanhados pela ONG.", "goal": 1200, "raised": 300, "category": "Saúde", "deadline": em_dias(40)},
        ],
        "projects": [],
        "opportunities": [
            {"title": "Tarde de jogos e música", "description": "Passe uma tarde jogando dominó, cantando e conversando com os idosos.", "category": "Idosos", "date": em_dias(5), "end_date": em_dias(5), "time": "15:00", "location": "Sede da Viver Bem, Centro", "slots": 10, "requirements": "Simpatia. Disponibilidade de 3 horas"},
        ],
    },
]


def obter_ou_criar_usuario(name, email, city, role, **extras):
    """extras: state, cep, phone (endereço e WhatsApp da conta)."""
    user = User.query.filter_by(email=email).first()
    if user:
        return user, False
    user = User(name=name, email=email, city=city, role=role, supporter=email in APOIADORES_DEMO, **extras)
    user.set_password(SENHA_DEMO)
    db.session.add(user)
    db.session.flush()  # gera o id sem fechar a transação
    return user, True


def popular():
    _, criado = obter_ou_criar_usuario(
        "Lucas Pereira", "usuario@setho.com", "João Pessoa", "user",
        state="PB", cep="58010000", phone="83988880001", cpf="39053344705",
    )
    print(("Criada" if criado else "Já existia") + " a conta usuario@setho.com")

    for item in ONGS:
        conta = item["conta"]
        user, _ = obter_ou_criar_usuario(**conta, role="ong")

        org = Organization.query.filter_by(user_id=user.id).first()
        if org:
            print(f"Já existia a ONG {org.name}")
            continue

        org = Organization(user_id=user.id, **item["org"])
        db.session.add(org)
        db.session.flush()
        for need in item["needs"]:
            db.session.add(Need(org_id=org.id, **need))
        for project in item["projects"]:
            db.session.add(Project(org_id=org.id, **project))
        for opp in item["opportunities"]:
            db.session.add(Opportunity(org_id=org.id, **opp))
        print(f"Criada a ONG {org.name} ({conta['email']})")

    db.session.commit()
    print("Seed concluído. Senha de todas as contas: " + SENHA_DEMO)


if __name__ == "__main__":
    with app.app_context():
        popular()
