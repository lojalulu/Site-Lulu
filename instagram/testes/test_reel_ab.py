"""Testes do teste A/B de duração, do peso das músicas e do registro por Reel (auditoria 01/01/2027).
Rodar: python -m pytest instagram/testes -q"""
import os, sys, random
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), "..", ".."))
import postar_reel as P


class Q:  # quadro falso (mesmos atributos usados pelo encurtar)
    def __init__(self, nome, dur, bloco=None, etiqueta=None, gancho=False):
        self.nome, self.dur, self.bloco, self.etiqueta, self.gancho = nome, dur, bloco, etiqueta, gancho
        self.texto, self.chamada = bloco is not None, None


def classico_venda():
    return [Q("gancho", 3.4, bloco="g", gancho=True), Q("duo", 2.3), Q("preco", 3.8, etiqueta="e"),
            Q("valor1", 3.2, bloco="v1"), Q("foto", 2.2), Q("duo2", 2.4), Q("valor2", 3.2, bloco="v2"), Q("final", 4.6)]


def test_curto_mantem_gancho_preco_valor_e_final():
    qs = P.encurtar(classico_venda())
    nomes = [q.nome for q in qs]
    assert nomes[0] == "gancho" and nomes[-1] == "final"
    assert "preco" in nomes and "valor1" in nomes
    assert "duo" not in nomes and "foto" not in nomes
    assert P.duracao_total(qs) <= P.MAX_CURTO


def test_curto_conteudo_sem_preco_fica_com_textos():
    qs = [Q("gancho", 3.4, bloco="g", gancho=True), Q("duo", 2.3), Q("v1", 3.2, bloco="a"),
          Q("foto", 2.2), Q("v2", 3.2, bloco="b"), Q("final", 4.6)]
    nomes = [q.nome for q in P.encurtar(qs)]
    assert nomes[0] == "gancho" and nomes[-1] == "final" and "v1" in nomes
    assert "duo" not in nomes and "foto" not in nomes


def test_curto_sem_texto_nem_preco_fica_com_uma_foto():
    qs = [Q("gancho", 3.4, bloco="g", gancho=True), Q("f1", 2.3), Q("f2", 2.3), Q("final", 4.6)]
    assert [q.nome for q in P.encurtar(qs)] == ["gancho", "f1", "final"]


def test_curto_respeita_ordem_original():
    qs = P.encurtar(classico_venda())
    ordem = [q.nome for q in classico_venda()]
    idx = [ordem.index(q.nome) for q in qs]
    assert idx == sorted(idx)


def test_escolher_duracao_respeita_variavel(monkeypatch):
    monkeypatch.setenv("REEL_DURACAO", "curto"); assert P.escolher_duracao() == "curto"
    monkeypatch.setenv("REEL_DURACAO", "normal"); assert P.escolher_duracao() == "normal"
    monkeypatch.setenv("REEL_DURACAO", ""); random.seed(1)
    c = Counter(P.escolher_duracao() for _ in range(2000))
    assert 0.4 < c["curto"] / 2000 < 0.6  # A/B meio a meio


def test_musica_upbeat_sai_menos_e_nao_repete_3_ultimas():
    random.seed(2)
    todas = sorted(m for m in os.listdir(P.MUSICAS) if m.endswith(".mp3"))
    rec = todas[:3]
    c = Counter(P.escolher_musica(rec) for _ in range(4000))
    assert not (set(c) & set(rec))
    up = sum(v for k, v in c.items() if k.startswith("upbeat-"))
    n_up = sum(1 for m in todas if m.startswith("upbeat-") and m not in rec)
    n_liv = len([m for m in todas if m not in rec])
    assert up / 4000 < 0.6 * n_up / n_liv  # bem abaixo da parte "justa"
    assert up > 0  # continua no rodízio


def test_registro_guarda_ultimos_120_sem_dado_pessoal():
    h = {}
    for i in range(130):
        P.registrar_reel(h, {"data": "2027-01-01", "slot": "noite", "modo": "venda", "angulo": "preco",
                             "formato": "rapido", "musica": "x.mp3", "duracao": "curto", "narrado": True,
                             "segundos": 11.2, "media_id": str(i)})
    assert len(h["log"]) == 120 and h["log"][-1]["media_id"] == "129"
    assert set(h["log"][0]) <= {"data", "slot", "modo", "angulo", "formato", "musica", "duracao", "narrado", "segundos", "media_id"}
