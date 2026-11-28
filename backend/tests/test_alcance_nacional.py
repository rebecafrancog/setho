"""SETHO no Brasil inteiro: aviso de novas vagas só para o estado da ONG."""

from datetime import date, timedelta

from documentos import novo_cpf
from models import User, db


def _conta(client, email, estado, cidade, cep):
    r = client.post("/auth/register", json={
        "name": "Pessoa " + estado, "email": email, "password": "Florescer2026", "role": "user",
        "city": cidade, "state": estado, "cep": cep, "phone": "(81) 98888-0000",
        "cpf": novo_cpf(),
    })
    assert r.status_code == 201
    return {"Authorization": "Bearer " + r.get_json()["access_token"]}


def _avisos(client, headers):
    return [n["text"] for n in client.get("/api/me/notifications", headers=headers).get_json()]


def _publicar_vaga(client, ong):
    r = client.post("/api/ong/opportunities", headers=ong, json={
        "title": "Mutirão de leitura", "description": "Leitura com as crianças.",
        "category": "Educação", "date": (date.today() + timedelta(days=10)).isoformat(),
        "endDate": (date.today() + timedelta(days=11)).isoformat(),
        "time": "09:00", "location": "Sede da ONG", "slots": 5,
    })
    assert r.status_code == 201


def test_vaga_nova_avisa_so_quem_e_do_mesmo_estado(client, ong_a):
    # A ONG A (Instituto Raízes do Amanhã) é da Paraíba.
    paraibana = _conta(client, "pb@setho.com", "PB", "João Pessoa", "58055-000")
    pernambucana = _conta(client, "pe@setho.com", "PE", "Recife", "50030-000")
    _publicar_vaga(client, ong_a)

    assert any("Mutirão de leitura" in t for t in _avisos(client, paraibana))
    assert not any("Mutirão de leitura" in t for t in _avisos(client, pernambucana))


def test_aviso_diz_a_cidade_da_vaga(client, ong_a):
    paraibana = _conta(client, "pb2@setho.com", "PB", "Campina Grande", "58400-000")
    _publicar_vaga(client, ong_a)
    assert any("Nova oportunidade em João Pessoa" in t for t in _avisos(client, paraibana))


def test_conta_antiga_sem_estado_continua_recebendo(client, app, ong_a):
    antiga = _conta(client, "antiga@setho.com", "SP", "São Paulo", "01001-000")
    with app.app_context():
        conta = User.query.filter_by(email="antiga@setho.com").first()
        conta.state = None  # como as contas criadas antes do campo estado
        db.session.commit()
    _publicar_vaga(client, ong_a)
    assert any("Mutirão de leitura" in t for t in _avisos(client, antiga))
