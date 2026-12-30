"""Execute com: python -m unittest"""

import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from banco import Alunos, Banco, Cursos, Matriculas, Professores
from modelos import Aluno, Curso, Matricula, Pessoa, Professor


class TestEscola(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        banco = Banco(Path(pasta.name) / "teste.db")
        self.alunos, self.professores = Alunos(banco), Professores(banco)
        self.cursos, self.matriculas = Cursos(banco), Matriculas(banco)
        self.prof = self.professores.salvar(Professor("Ana", date(1980, 5, 1), "Python"))
        self.curso = self.cursos.salvar(Curso("POO", 40, self.prof))
        self.aluno = self.alunos.salvar(Aluno("José Silva", date(2005, 1, 2), "1a"))

    def test_pessoa_e_abstrata(self):
        with self.assertRaises(TypeError):
            Pessoa("X", date(2000, 1, 1))

    def test_idade_antes_e_depois_do_aniversario(self):
        hoje = date.today()
        self.assertEqual(Aluno("A", date(hoje.year - 10, 1, 1), "1").idade, 10)
        if (hoje.month, hoje.day) != (12, 31):
            self.assertEqual(Aluno("A", date(hoje.year - 10, 12, 31), "1").idade, 9)

    def test_validacoes(self):
        for criar in (
            lambda: Aluno("  ", date(2000, 1, 1), "1"),
            lambda: Aluno("A", date(2999, 1, 1), "1"),
            lambda: Curso("C", 0, self.prof),
            lambda: Matricula(self.aluno, self.curso, 11),
        ):
            with self.assertRaises(ValueError):
                criar()

    def test_crud(self):
        self.aluno.turma = "2b"
        self.alunos.salvar(self.aluno)
        self.assertEqual(self.alunos.buscar(self.aluno.cod).turma, "2B")
        self.assertEqual(len(self.alunos.listar()), 1)
        self.assertTrue(self.alunos.excluir(self.aluno.cod))
        self.assertIsNone(self.alunos.buscar(self.aluno.cod))

    def test_busca_ignora_acento_e_nao_sofre_injection(self):
        self.assertEqual(len(self.alunos.buscar_por_nome("JOSE")), 1)
        self.assertEqual(self.alunos.buscar_por_nome("' OR 1=1 --"), [])
        self.assertEqual(self.alunos.buscar_por_nome("%"), [])

    def test_matricula_nota_e_situacao(self):
        m = self.matriculas.salvar(Matricula(self.aluno, self.curso))
        self.assertEqual(m.situacao, "Cursando")
        for nota, situacao in ((7, "Aprovado"), (6.9, "Reprovado"), (0, "Reprovado")):
            m.nota = nota
            self.matriculas.salvar(m)
            self.assertEqual(self.matriculas.do_aluno(self.aluno.cod)[0].situacao, situacao)
        with self.assertRaises(sqlite3.IntegrityError):
            self.matriculas.salvar(Matricula(self.aluno, self.curso))

    def test_integridade_nas_exclusoes(self):
        self.matriculas.salvar(Matricula(self.aluno, self.curso))
        with self.assertRaises(sqlite3.IntegrityError):
            self.professores.excluir(self.prof.cod)
        with self.assertRaises(sqlite3.IntegrityError):
            self.cursos.excluir(self.curso.cod)
        self.alunos.excluir(self.aluno.cod)
        self.assertEqual(self.matriculas.listar(), [])


if __name__ == "__main__":
    unittest.main()
