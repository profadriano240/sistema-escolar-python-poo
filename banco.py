"""Acesso ao SQLite. Todo o SQL do sistema fica neste arquivo."""

import sqlite3
import unicodedata
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from modelos import Aluno, Curso, Matricula, Professor

CAMINHO_PADRAO = Path(__file__).resolve().parent / "escola.db"

TABELAS = """
CREATE TABLE IF NOT EXISTS alunos (
    cod        INTEGER PRIMARY KEY AUTOINCREMENT,
    nome       TEXT NOT NULL,
    nascimento TEXT NOT NULL,
    turma      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS professores (
    cod           INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL,
    nascimento    TEXT NOT NULL,
    especialidade TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cursos (
    cod           INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL UNIQUE,
    carga_horaria INTEGER NOT NULL CHECK (carga_horaria > 0),
    professor_cod INTEGER NOT NULL REFERENCES professores (cod) ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS matriculas (
    cod       INTEGER PRIMARY KEY AUTOINCREMENT,
    aluno_cod INTEGER NOT NULL REFERENCES alunos (cod) ON DELETE CASCADE,
    curso_cod INTEGER NOT NULL REFERENCES cursos (cod) ON DELETE RESTRICT,
    nota      REAL CHECK (nota BETWEEN 0 AND 10),
    UNIQUE (aluno_cod, curso_cod)
);
"""


def normalizar(texto: str) -> str:
    """Tira acentos e maiúsculas, para 'jose' encontrar 'José'."""
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


class Banco:
    """Abre conexões e cria as tabelas."""

    def __init__(self, caminho: str | Path = CAMINHO_PADRAO):
        self.caminho = caminho
        with self.conectar() as con:
            con.executescript(TABELAS)

    @contextmanager
    def conectar(self):
        con = sqlite3.connect(self.caminho)
        try:
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys = ON")  # o SQLite desliga por padrão
            con.create_function("normalizar", 1, normalizar, deterministic=True)
            with con:  # commit se der certo, rollback se der erro
                yield con
        finally:
            con.close()


class Repositorio:
    """CRUD comum a todas as tabelas. As filhas dizem qual é a tabela e a conversão."""

    tabela: str
    colunas: tuple[str, ...]
    consulta: str  # SELECT base, sem WHERE nem ORDER BY
    ordem: str

    def __init__(self, banco: Banco):
        self.banco = banco

    def _para_linha(self, obj) -> tuple:
        raise NotImplementedError

    def _para_objeto(self, linha: sqlite3.Row):
        raise NotImplementedError

    def _selecionar(self, onde: str = "", parametros: tuple = ()) -> list:
        with self.banco.conectar() as con:
            linhas = con.execute(f"{self.consulta} {onde} ORDER BY {self.ordem}", parametros)
            return [self._para_objeto(linha) for linha in linhas]

    def salvar(self, obj):
        """Insere se o objeto é novo; atualiza se ele já tem código."""
        valores = self._para_linha(obj)
        with self.banco.conectar() as con:
            if obj.cod is None:
                marcas = ", ".join("?" * len(self.colunas))
                cursor = con.execute(
                    f"INSERT INTO {self.tabela} ({', '.join(self.colunas)}) VALUES ({marcas})", valores
                )
                obj.cod = cursor.lastrowid
            else:
                campos = ", ".join(f"{c} = ?" for c in self.colunas)
                con.execute(f"UPDATE {self.tabela} SET {campos} WHERE cod = ?", (*valores, obj.cod))
        return obj

    def listar(self) -> list:
        return self._selecionar()

    def buscar(self, cod: int):
        achados = self._selecionar(f"WHERE {self.tabela}.cod = ?", (cod,))
        return achados[0] if achados else None

    def buscar_por_nome(self, termo: str) -> list:
        return self._selecionar(
            f"WHERE instr(normalizar({self.tabela}.nome), normalizar(?)) > 0", (termo,)
        )

    def excluir(self, cod: int) -> bool:
        with self.banco.conectar() as con:
            return con.execute(f"DELETE FROM {self.tabela} WHERE cod = ?", (cod,)).rowcount > 0


class Alunos(Repositorio):
    tabela = "alunos"
    colunas = ("nome", "nascimento", "turma")
    consulta = "SELECT * FROM alunos"
    ordem = "normalizar(nome)"

    def _para_linha(self, a: Aluno):
        return a.nome, a.nascimento.isoformat(), a.turma

    def _para_objeto(self, l):
        return Aluno(l["nome"], date.fromisoformat(l["nascimento"]), l["turma"], l["cod"])


class Professores(Repositorio):
    tabela = "professores"
    colunas = ("nome", "nascimento", "especialidade")
    consulta = "SELECT * FROM professores"
    ordem = "normalizar(nome)"

    def _para_linha(self, p: Professor):
        return p.nome, p.nascimento.isoformat(), p.especialidade

    def _para_objeto(self, l):
        return Professor(l["nome"], date.fromisoformat(l["nascimento"]), l["especialidade"], l["cod"])


class Cursos(Repositorio):
    tabela = "cursos"
    colunas = ("nome", "carga_horaria", "professor_cod")
    consulta = """
        SELECT cursos.*, p.nome AS p_nome, p.nascimento AS p_nasc, p.especialidade AS p_esp
        FROM cursos JOIN professores p ON p.cod = cursos.professor_cod"""
    ordem = "normalizar(cursos.nome)"

    def _para_linha(self, c: Curso):
        return c.nome, c.carga_horaria, c.professor.cod

    def _para_objeto(self, l):
        professor = Professor(l["p_nome"], date.fromisoformat(l["p_nasc"]), l["p_esp"], l["professor_cod"])
        return Curso(l["nome"], l["carga_horaria"], professor, l["cod"])


class Matriculas(Repositorio):
    tabela = "matriculas"
    colunas = ("aluno_cod", "curso_cod", "nota")
    consulta = """
        SELECT matriculas.*,
               a.nome AS a_nome, a.nascimento AS a_nasc, a.turma AS a_turma,
               c.nome AS c_nome, c.carga_horaria AS c_carga, c.professor_cod AS p_cod,
               p.nome AS p_nome, p.nascimento AS p_nasc, p.especialidade AS p_esp
        FROM matriculas
        JOIN alunos a ON a.cod = matriculas.aluno_cod
        JOIN cursos c ON c.cod = matriculas.curso_cod
        JOIN professores p ON p.cod = c.professor_cod"""
    ordem = "normalizar(a.nome), normalizar(c.nome)"

    def _para_linha(self, m: Matricula):
        return m.aluno.cod, m.curso.cod, m.nota

    def _para_objeto(self, l):
        aluno = Aluno(l["a_nome"], date.fromisoformat(l["a_nasc"]), l["a_turma"], l["aluno_cod"])
        professor = Professor(l["p_nome"], date.fromisoformat(l["p_nasc"]), l["p_esp"], l["p_cod"])
        curso = Curso(l["c_nome"], l["c_carga"], professor, l["curso_cod"])
        return Matricula(aluno, curso, l["nota"], l["cod"])

    def do_aluno(self, aluno_cod: int) -> list[Matricula]:
        return self._selecionar("WHERE matriculas.aluno_cod = ?", (aluno_cod,))

    def buscar_por_nome(self, termo: str) -> list[Matricula]:
        return self._selecionar("WHERE instr(normalizar(a.nome), normalizar(?)) > 0", (termo,))
