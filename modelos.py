"""Classes do domínio: aqui não há SQL nem input()/print()."""

from abc import ABC, abstractmethod
from datetime import date

NOTA_APROVACAO = 7.0


class Pessoa(ABC):
    """Classe abstrata: só existem alunos e professores, nunca uma 'pessoa' pura."""

    def __init__(self, nome: str, nascimento: date, cod: int | None = None):
        self.cod = cod  # None enquanto não for salvo no banco
        self.nome = nome
        self.nascimento = nascimento

    @property
    def nome(self) -> str:
        return self._nome

    @nome.setter
    def nome(self, valor: str):
        valor = " ".join(valor.split())
        if not valor:
            raise ValueError("O nome é obrigatório.")
        self._nome = valor

    @property
    def nascimento(self) -> date:
        return self._nascimento

    @nascimento.setter
    def nascimento(self, valor: date):
        if not date(1900, 1, 1) <= valor <= date.today():
            raise ValueError("Data de nascimento fora do intervalo aceito.")
        self._nascimento = valor

    @property
    def idade(self) -> int:
        hoje = date.today()
        ainda_nao_fez = (hoje.month, hoje.day) < (self.nascimento.month, self.nascimento.day)
        return hoje.year - self.nascimento.year - ainda_nao_fez

    @abstractmethod
    def apresentar(self) -> str:
        """Cada tipo de pessoa se apresenta do seu jeito (polimorfismo)."""


class Aluno(Pessoa):
    def __init__(self, nome: str, nascimento: date, turma: str, cod: int | None = None):
        super().__init__(nome, nascimento, cod)
        self.turma = turma

    @property
    def turma(self) -> str:
        return self._turma

    @turma.setter
    def turma(self, valor: str):
        valor = valor.strip().upper()
        if not valor:
            raise ValueError("A turma é obrigatória.")
        self._turma = valor

    def apresentar(self) -> str:
        return f"{self.nome}, {self.idade} anos, aluno(a) da turma {self.turma}"


class Professor(Pessoa):
    def __init__(self, nome: str, nascimento: date, especialidade: str, cod: int | None = None):
        super().__init__(nome, nascimento, cod)
        self.especialidade = especialidade

    @property
    def especialidade(self) -> str:
        return self._especialidade

    @especialidade.setter
    def especialidade(self, valor: str):
        valor = valor.strip()
        if not valor:
            raise ValueError("A especialidade é obrigatória.")
        self._especialidade = valor

    def apresentar(self) -> str:
        return f"{self.nome}, {self.idade} anos, professor(a) de {self.especialidade}"


class Curso:
    """Agregação: o curso TEM UM professor, que existe independente dele."""

    def __init__(self, nome: str, carga_horaria: int, professor: Professor, cod: int | None = None):
        self.cod = cod
        self.nome = nome
        self.carga_horaria = carga_horaria
        self.professor = professor

    @property
    def nome(self) -> str:
        return self._nome

    @nome.setter
    def nome(self, valor: str):
        valor = valor.strip()
        if not valor:
            raise ValueError("O nome do curso é obrigatório.")
        self._nome = valor

    @property
    def carga_horaria(self) -> int:
        return self._carga_horaria

    @carga_horaria.setter
    def carga_horaria(self, valor: int):
        if valor <= 0:
            raise ValueError("A carga horária deve ser maior que zero.")
        self._carga_horaria = valor


class Matricula:
    """Liga um aluno a um curso e guarda a nota."""

    def __init__(self, aluno: Aluno, curso: Curso, nota: float | None = None, cod: int | None = None):
        self.cod = cod
        self.aluno = aluno
        self.curso = curso
        self.nota = nota

    @property
    def nota(self) -> float | None:
        return self._nota

    @nota.setter
    def nota(self, valor: float | None):
        if valor is not None and not 0 <= valor <= 10:
            raise ValueError("A nota deve estar entre 0 e 10.")
        self._nota = valor

    @property
    def situacao(self) -> str:
        if self.nota is None:
            return "Cursando"
        return "Aprovado" if self.nota >= NOTA_APROVACAO else "Reprovado"
