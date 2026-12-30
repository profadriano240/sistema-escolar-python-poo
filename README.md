# Sistema Escolar em Python (POO + SQLite)

Sistema de terminal para cadastrar alunos, professores e cursos, fazer matrículas, lançar notas e ver boletins.

Inspirado no tema da [Aula 26 do Curso de Python POO, do Curso em Vídeo](https://youtu.be/Q0NDjO3kd4w).
**Não é uma cópia do código da aula:** não foi possível acessar o conteúdo do vídeo. O projeto parte do título
e da modelagem de aulas anteriores do curso (`Pessoa` → `Aluno` e `Professor`, CRUD com SQLite).

## Como usar

Precisa do Python 3.10 ou mais novo. Não há nada para instalar.

```
python main.py             # abre o sistema (cria escola.db na primeira vez)
python -m unittest         # roda os testes
```

Comece por um professor, depois um curso, um aluno e, por fim, a matrícula.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `modelos.py` | Classes e regras: herança, abstração, encapsulamento, polimorfismo |
| `banco.py` | Tabelas e todo o SQL |
| `main.py` | Menus e leitura do teclado |
| `test_escola.py` | Testes automáticos |

## Regras

- Aprovação com nota 7 ou mais (`NOTA_APROVACAO` em `modelos.py`).
- Um aluno não pode se matricular duas vezes no mesmo curso.
- Excluir um aluno apaga as matrículas e notas dele.
- Não dá para excluir professor com curso, nem curso com matrícula.
