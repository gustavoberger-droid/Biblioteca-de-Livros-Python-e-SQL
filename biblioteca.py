#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==========================================================
# GERENCIADOR DE LIVROS / BIBLIOTECA PESSOAL
# ----------------------------------------------------------
# Esse projeto serve pra organizar os livros que li,
# que estou lendo e que ainda quero ler.
# Usei Python + SQLite porque queria algo simples e funcional.
# ==========================================================

import sqlite3
from datetime import datetime
import csv
import os
import sys

# Nome do arquivo do banco de dados
DB_NAME = "biblioteca.db"

# Status possíveis pra um livro
STATUS_VALIDOS = {
    "1": "não lido",
    "2": "lendo",
    "3": "lido",
}

# ----------------------------------------------------------
# Parte de BANCO DE DADOS
# ----------------------------------------------------------

# Função pra conectar ao banco (cria o arquivo se não existir)
def conectar():
    return sqlite3.connect(DB_NAME)

# Cria a tabela se ainda não existir
def init_db():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS books (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              titulo TEXT NOT NULL,
              autor TEXT,
              tema TEXT,
              status TEXT CHECK(status IN ('lido','lendo','não lido')) DEFAULT 'não lido',
              criado_em TEXT NOT NULL,
              atualizado_em TEXT NOT NULL
            )
        """)
        conn.commit()

# Retorna a data/hora atual formatadinha
def agora():
    return datetime.now().isoformat(timespec="seconds")

# ----------------------------------------------------------
# FUNÇÕES PRINCIPAIS
# ----------------------------------------------------------

# Adicionar novo livro
def adicionar_livro(titulo, autor, tema, status="não lido"):
    with conectar() as conn:
        conn.execute(
            "INSERT INTO books(titulo, autor, tema, status, criado_em, atualizado_em) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (titulo.strip(), autor.strip() if autor else None, tema.strip() if tema else None,
             status, agora(), agora())
        )
        conn.commit()

# Listar todos os livros (com opção de ordenar)
def listar_livros(order_by="id"):
    ordem = order_by if order_by in {"id","titulo","autor","status","tema","atualizado_em"} else "id"
    with conectar() as conn:
        cur = conn.execute(f"SELECT id, titulo, autor, tema, status, atualizado_em FROM books ORDER BY {ordem} COLLATE NOCASE")
        return cur.fetchall()

# Buscar livro por título ou autor (case-insensitive)
def buscar(term):
    q = f"%{term.lower().strip()}%"
    with conectar() as conn:
        cur = conn.execute("""
            SELECT id, titulo, autor, tema, status, atualizado_em
            FROM books
            WHERE lower(titulo) LIKE ? OR lower(autor) LIKE ?
            ORDER BY atualizado_em DESC
        """, (q, q))
        return cur.fetchall()

# Atualizar apenas o status do livro (ex: de "lendo" pra "lido")
def atualizar_status(book_id, novo_status):
    with conectar() as conn:
        cur = conn.execute("UPDATE books SET status=?, atualizado_em=? WHERE id=?",
                           (novo_status, agora(), book_id))
        conn.commit()
        return cur.rowcount

# Editar dados do livro (caso queira mudar título, autor, etc)
def editar_livro(book_id, titulo=None, autor=None, tema=None):
    with conectar() as conn:
        campos, valores = [], []
        if titulo is not None:
            campos.append("titulo=?")
            valores.append(titulo.strip())
        if autor is not None:
            campos.append("autor=?")
            valores.append(autor.strip() or None)
        if tema is not None:
            campos.append("tema=?")
            valores.append(tema.strip() or None)
        if not campos:
            return 0
        campos.append("atualizado_em=?")
        valores.append(agora())
        valores.append(book_id)
        sql = f"UPDATE books SET {', '.join(campos)} WHERE id=?"
        cur = conn.execute(sql, valores)
        conn.commit()
        return cur.rowcount

# Remover livro do banco
def remover_livro(book_id):
    with conectar() as conn:
        cur = conn.execute("DELETE FROM books WHERE id=?", (book_id,))
        conn.commit()
        return cur.rowcount

# Mostrar quantos livros estão lidos, lendo e não lidos
def estatisticas():
    with conectar() as conn:
        cur = conn.execute("""
            SELECT status, COUNT(*) FROM books GROUP BY status
        """)
        data = dict(cur.fetchall())
        total = sum(data.values())
        for s in ("não lido","lendo","lido"):
            data.setdefault(s, 0)
        return total, data

# Exportar tudo pra CSV (pra abrir no Excel depois, se quiser)
def exportar_csv(caminho="biblioteca_export.csv"):
    with conectar() as conn:
        cur = conn.execute("SELECT id, titulo, autor, tema, status, criado_em, atualizado_em FROM books ORDER BY id")
        rows = cur.fetchall()
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id","titulo","autor","tema","status","criado_em","atualizado_em"])
        w.writerows(rows)
    return os.path.abspath(caminho)

# ----------------------------------------------------------
# INTERFACE NO TERMINAL (menu bonitinho)
# ----------------------------------------------------------

# Entrada obrigatória (repete até digitar algo)
def input_nao_vazio(msg):
    while True:
        v = input(msg).strip()
        if v:
            return v
        print("⚠️  Campo obrigatório.")

# Menu pra escolher status de forma mais intuitiva
def escolher_status(msg="Escolha o status [1] não lido, [2] lendo, [3] lido: "):
    while True:
        s = input(msg).strip()
        if s in STATUS_VALIDOS:
            return STATUS_VALIDOS[s]
        print("Opção inválida. Tente novamente.")

# Imprimir lista de livros bonitinha
def imprimir_livros(rows):
    if not rows:
        print("Nenhum registro encontrado.")
        return
    print("-"*80)
    for (id_, titulo, autor, tema, status, atualizado_em) in rows:
        print(f"[{id_:03d}] {titulo}")
        print(f"     Autor: {autor or '—'} | Tema: {tema or '—'} | Status: {status} | Atualizado: {atualizado_em}")
    print("-"*80)

# Menu principal
def menu():
    print("""
==================== GERENCIADOR DE LIVROS ====================
[1] Adicionar livro
[2] Listar todos
[3] Buscar por título/autor
[4] Atualizar status
[5] Editar cadastro (título/autor/tema)
[6] Remover livro
[7] Estatísticas
[8] Exportar CSV
[0] Sair
===============================================================
""")

# ----------------------------------------------------------
# LOOP PRINCIPAL
# ----------------------------------------------------------

def main():
    init_db()
    while True:
        menu()
        opc = input("Escolha uma opção: ").strip()

        # 1 - Adicionar novo livro
        if opc == "1":
            titulo = input_nao_vazio("Título: ")
            autor = input("Autor (opcional): ")
            tema = input("Tema (opcional): ")
            status = escolher_status()
            adicionar_livro(titulo, autor, tema, status)
            print("✅ Livro cadastrado com sucesso!")

        # 2 - Listar livros
        elif opc == "2":
            ordem = input("Ordenar por (id/titulo/autor/status/tema/atualizado_em)? [id]: ").strip().lower() or "id"
            rows = listar_livros(order_by=ordem)
            imprimir_livros(rows)

        # 3 - Buscar por nome ou autor
        elif opc == "3":
            termo = input_nao_vazio("Buscar por: ")
            rows = buscar(termo)
            imprimir_livros(rows)

        # 4 - Atualizar status
        elif opc == "4":
            try:
                book_id = int(input_nao_vazio("ID do livro: "))
            except ValueError:
                print("ID inválido.")
                continue
            novo = escolher_status()
            if atualizar_status(book_id, novo):
                print("✅ Status atualizado!")
            else:
                print("⚠️  ID não encontrado.")

        # 5 - Editar informações
        elif opc == "5":
            try:
                book_id = int(input_nao_vazio("ID do livro: "))
            except ValueError:
                print("ID inválido.")
                continue
            print("Deixe em branco para manter o valor atual.")
            t = input("Novo título: ")
            a = input("Novo autor: ")
            tm = input("Novo tema: ")
            t = (t if t.strip() else None)
            a = (a if a != "" else "")
            tm = (tm if tm != "" else "")
            if editar_livro(book_id, t, a, tm):
                print("✅ Registro atualizado!")
            else:
                print("⚠️  Nada foi alterado (confira o ID).")

        # 6 - Remover livro
        elif opc == "6":
            try:
                book_id = int(input_nao_vazio("ID do livro a remover: "))
            except ValueError:
                print("ID inválido.")
                continue
            if remover_livro(book_id):
                print("🗑️  Livro removido com sucesso.")
            else:
                print("⚠️  ID não encontrado.")

        # 7 - Estatísticas
        elif opc == "7":
            total, data = estatisticas()
            print(f"Total de livros: {total}")
            print(f"• Não lido: {data['não lido']}")
            print(f"• Lendo:    {data['lendo']}")
            print(f"• Lido:     {data['lido']}")

        # 8 - Exportar CSV
        elif opc == "8":
            caminho = exportar_csv()
            print(f"📄 Exportado para: {caminho}")

        # 0 - Sair
        elif opc == "0":
            print("Até mais! 👋")
            sys.exit(0)

        else:
            print("Opção inválida. Tente novamente.")

# ----------------------------------------------------------
# Executa o programa
# ----------------------------------------------------------
if __name__ == "__main__":
    main()
