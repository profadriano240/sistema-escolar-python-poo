"""Menus do Sistema Escolar. Execute com: python main.py"""

import sqlite3
from datetime import date, datetime

from banco import Alunos, Banco, Cursos, Matriculas, Professores
from modelos import Aluno, Curso, Matricula, Professor


# ---------- entrada e saída ----------

def ler(rotulo: str, converter=str, atual=None):
    """Pergunta até receber um valor válido. Com 'atual', Enter mantém o valor."""
    dica = "" if atual is None else f" [{formatar(atual)}]"
    while True:
        texto = input(f"{rotulo}{dica}: ").strip()
        if not texto and atual is not None:
            return atual
        if not texto:
            print("[ERRO] Campo obrigatório.")
            continue
        try:
            return converter(texto)
        except ValueError:
            print("[ERRO] Valor inválido.")


def para_data(texto: str) -> date:
    return datetime.strptime(texto, "%d/%m/%Y").date()


def para_float(texto: str) -> float:
    return float(texto.replace(",", "."))


def formatar(valor) -> str:
    if valor is None:
        return "-"
    if isinstance(valor, date):
        return f"{valor:%d/%m/%Y}"
    if isinstance(valor, float):
        return f"{valor:.1f}".replace(".", ",")
    return str(valor)


def tabela(titulos: tuple, linhas: list[tuple]):
    if not linhas:
        print("[AVISO] Nenhum registro encontrado.")
        return
    textos = [titulos, *(tuple(formatar(v) for v in linha) for linha in linhas)]
    larguras = [max(len(t[i]) for t in textos) for i in range(len(titulos))]
    print()
    for n, linha in enumerate(textos):
        print("  ".join(v.ljust(tam) for v, tam in zip(linha, larguras)).rstrip())
        if n == 0:
            print("  ".join("-" * tam for tam in larguras))


# ---------- telas ----------

class Tela:
    """Menu de CRUD. Cada filha diz como mostrar e como preencher o seu objeto."""

    titulo: str
    titulos: tuple

    def __init__(self, repo):
        self.repo = repo

    def linha(self, obj) -> tuple:
        raise NotImplementedError

    def formulario(self, obj=None):
        """Sem obj, cria um novo; com obj, altera os dados dele."""
        raise NotImplementedError

    def mostrar(self, objetos: list):
        tabela(self.titulos, [self.linha(o) for o in objetos])

    def escolher(self, rotulo: str = "Código"):
        self.mostrar(self.repo.listar())
        obj = self.repo.buscar(ler(rotulo, int))
        if obj is None:
            raise ValueError("Código não encontrado.")
        return obj

    def cadastrar(self):
        obj = self.repo.salvar(self.formulario())
        print(f"[OK] Cadastrado com o código {obj.cod}.")

    def listar(self):
        self.mostrar(self.repo.listar())

    def buscar(self):
        self.mostrar(self.repo.buscar_por_nome(ler("Nome (ou parte dele)")))

    def atualizar(self):
        obj = self.escolher()
        print("Pressione Enter para manter o valor atual.")
        self.repo.salvar(self.formulario(obj))
        print("[OK] Dados atualizados.")

    def excluir(self):
        obj = self.escolher()
        self.mostrar([obj])
        if input("Confirma a exclusão? [s/N] ").strip().lower() == "s":
            self.repo.excluir(obj.cod)
            print("[OK] Registro excluído.")
        else:
            print("Exclusão cancelada.")

    def abrir(self):
        menu(self.titulo, [
            ("Cadastrar", self.cadastrar),
            ("Listar", self.listar),
            ("Buscar por nome", self.buscar),
            ("Atualizar", self.atualizar),
            ("Excluir", self.excluir),
        ], "Voltar")


class TelaAlunos(Tela):
    titulo = "ALUNOS"
    titulos = ("CÓD", "NOME", "NASCIMENTO", "IDADE", "TURMA")

    def linha(self, a):
        return a.cod, a.nome, a.nascimento, a.idade, a.turma

    def formulario(self, a=None):
        return Aluno(
            ler("Nome", atual=a and a.nome),
            ler("Nascimento (dd/mm/aaaa)", para_data, a and a.nascimento),
            ler("Turma", atual=a and a.turma),
            a and a.cod,
        )


class TelaProfessores(Tela):
    titulo = "PROFESSORES"
    titulos = ("CÓD", "NOME", "NASCIMENTO", "IDADE", "ESPECIALIDADE")

    def linha(self, p):
        return p.cod, p.nome, p.nascimento, p.idade, p.especialidade

    def formulario(self, p=None):
        return Professor(
            ler("Nome", atual=p and p.nome),
            ler("Nascimento (dd/mm/aaaa)", para_data, p and p.nascimento),
            ler("Especialidade", atual=p and p.especialidade),
            p and p.cod,
        )


class TelaCursos(Tela):
    titulo = "CURSOS"
    titulos = ("CÓD", "CURSO", "HORAS", "PROFESSOR")

    def __init__(self, repo, professores: TelaProfessores):
        super().__init__(repo)
        self.professores = professores

    def linha(self, c):
        return c.cod, c.nome, c.carga_horaria, c.professor.nome

    def formulario(self, c=None):
        nome = ler("Nome do curso", atual=c and c.nome)
        horas = ler("Carga horária", int, c and c.carga_horaria)
        if c and input(f"Trocar o professor {c.professor.nome}? [s/N] ").strip().lower() != "s":
            professor = c.professor
        else:
            professor = self.professores.escolher("Código do professor")
        return Curso(nome, horas, professor, c and c.cod)


class TelaMatriculas(Tela):
    titulo = "MATRÍCULAS E NOTAS"
    titulos = ("CÓD", "ALUNO", "CURSO", "NOTA", "SITUAÇÃO")

    def __init__(self, repo, alunos: TelaAlunos, cursos: TelaCursos):
        super().__init__(repo)
        self.alunos = alunos
        self.cursos = cursos

    def linha(self, m):
        return m.cod, m.aluno.nome, m.curso.nome, m.nota, m.situacao

    def formulario(self, m=None):
        return Matricula(
            self.alunos.escolher("Código do aluno"),
            self.cursos.escolher("Código do curso"),
        )

    def lancar_nota(self):
        matricula = self.escolher("Código da matrícula")
        matricula.nota = ler("Nota (0 a 10)", para_float, matricula.nota)
        self.repo.salvar(matricula)
        print(f"[OK] Nota lançada. Situação: {matricula.situacao}.")

    def boletim(self):
        aluno = self.alunos.escolher("Código do aluno")
        matriculas = self.repo.do_aluno(aluno.cod)
        print(f"\nBOLETIM: {aluno.apresentar()}")
        tabela(
            ("CURSO", "PROFESSOR", "NOTA", "SITUAÇÃO"),
            [(m.curso.nome, m.curso.professor.nome, m.nota, m.situacao) for m in matriculas],
        )
        notas = [m.nota for m in matriculas if m.nota is not None]
        if notas:
            print(f"\nMédia geral: {formatar(sum(notas) / len(notas))}")

    def abrir(self):
        menu(self.titulo, [
            ("Matricular aluno", self.cadastrar),
            ("Listar matrículas", self.listar),
            ("Buscar por nome do aluno", self.buscar),
            ("Lançar nota", self.lancar_nota),
            ("Boletim do aluno", self.boletim),
            ("Cancelar matrícula", self.excluir),
        ], "Voltar")


# ---------- menus ----------

def menu(titulo: str, opcoes: list[tuple], sair: str):
    while True:
        print("\n" + "=" * 34)
        print(titulo.center(34).rstrip())
        print("=" * 34)
        for n, (rotulo, _) in enumerate(opcoes, start=1):
            print(f"{n} - {rotulo}")
        print(f"0 - {sair}")
        print("=" * 34)

        escolha = input("Escolha uma opção: ").strip()
        if escolha == "0":
            return
        if escolha not in {str(n) for n in range(1, len(opcoes) + 1)}:
            print("[ERRO] Opção inválida.")
            continue
        try:
            opcoes[int(escolha) - 1][1]()
        except ValueError as erro:  # regras das classes em modelos.py
            print(f"[ERRO] {erro}")
        except sqlite3.IntegrityError as erro:
            if "UNIQUE" in str(erro):
                print("[ERRO] Esse registro já existe.")
            else:
                print("[ERRO] Operação recusada: há outros registros ligados a este.")
        except sqlite3.Error as erro:
            print(f"[ERRO] Falha no banco de dados: {erro}")


def main():
    try:
        banco = Banco()
    except sqlite3.Error as erro:
        raise SystemExit(f"[ERRO] Não foi possível abrir o banco: {erro}")

    alunos = TelaAlunos(Alunos(banco))
    professores = TelaProfessores(Professores(banco))
    cursos = TelaCursos(Cursos(banco), professores)
    matriculas = TelaMatriculas(Matriculas(banco), alunos, cursos)

    try:
        menu("SISTEMA ESCOLAR", [
            ("Alunos", alunos.abrir),
            ("Professores", professores.abrir),
            ("Cursos", cursos.abrir),
            ("Matrículas e notas", matriculas.abrir),
        ], "Sair")
    except (KeyboardInterrupt, EOFError):
        print()
    print("Até logo!")


if __name__ == "__main__":
    main()
