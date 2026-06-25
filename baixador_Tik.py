import os
import re
import time
from tkinter import Tk, Label, Text, Button, Scrollbar, END
from tkinter import messagebox, ttk
from threading import Thread

import requests

# Importações do Selenium para controlar o navegador e aguardar elementos
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


class TikTokDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Stash | TikTok Bulk Downloader")
        self.root.geometry("580x500")

        # Paleta de cores minimalista e moderna (Dark/Chocolate/Beige)
        self.bg_color = "#1e1b18"       # Fundo escuro aconchegante
        self.card_color = "#2a2421"     # Fundo dos elementos internos
        self.accent_color = "#e89149"   # Laranja/Bege sofisticado para o botão
        self.text_color = "#f5f2eb"     # Texto claro

        self.root.configure(bg=self.bg_color)

        # Configurando estilo para a barra de progresso do Tkinter
        self.style = ttk.Style()
        self.style.theme_use("default")
        self.style.configure(
            "TProgressbar",
            thickness=8,
            background=self.accent_color,
            troughcolor=self.card_color,
            borderwidth=0,
        )

        self.criar_interface()

    def criar_interface(self):
        """Monta o visual limpo e direto da aplicação."""

        # Título principal com fonte Serif elegante
        self.lbl_titulo = Label(
            self.root,
            text="TikTok Video Downloader",
            font=("Georgia", 16, "bold"),
            bg=self.bg_color,
            fg=self.text_color,
        )
        self.lbl_titulo.pack(pady=(20, 5))

        # Subtítulo explicativo
        self.lbl_sub = Label(
            self.root,
            text="Insira um link do TikTok por linha:",
            font=("Arial", 10),
            bg=self.bg_color,
            fg="#a09890",
        )
        self.lbl_sub.pack(pady=(0, 10))

        # Caixa de texto para colar os links (com Scrollbar lateral)
        self.txt_links = Text(
            self.root,
            font=("Consolas", 10),
            bg=self.card_color,
            fg=self.text_color,
            insertbackground=self.text_color,
            relief="flat",
            bd=0,
            wrap="word",
        )
        self.txt_links.pack(padx=25, pady=5, fill="both", expand=True)

        # Botão principal de ação
        self.btn_iniciar = Button(
            self.root,
            text="Iniciar Automação",
            font=("Arial", 11, "bold"),
            bg=self.accent_color,
            fg="#1e1b18",
            activebackground="#cf7d3a",
            activeforeground="#1e1b18",
            relief="flat",
            cursor="hand2",
            command=self.disparar_automacao,
        )
        self.btn_iniciar.pack(fill="x", padx=25, pady=(15, 10))

        # Barra de progresso discreta
        self.progress = ttk.Progressbar(
            self.root, mode="determinate", style="TProgressbar"
        )
        self.progress.pack(fill="x", padx=25, pady=(0, 5))

        # Label de Status para acompanhar o progresso em tempo real
        self.lbl_status = Label(
            self.root,
            text="Status: Aguardando comandos...",
            font=("Arial", 9, "italic"),
            bg=self.bg_color,
            fg="#008000",
        )
        self.lbl_status.pack(pady=(5, 15))

    def atualizar_status(self, texto, cor="#b5ae10"):
        """Função utilitária para atualizar o texto de status na interface de forma segura."""
        self.lbl_status.config(text=f"Status: {texto}", fg=cor)
        self.root.update_idletasks()

    def disparar_automacao(self):
        """Inicia a automação em uma Thread separada para não travar a janela do Tkinter."""
        links_texto = self.txt_links.get("1.0", END).strip()
        if not links_texto:
            messagebox.showwarning("Aviso", "Por favor, insira pelo menos um link válido.")
            return

        # Separa o texto por linhas e remove linhas vazias acidentais
        lista_links = [link.strip() for link in links_texto.split("\n") if link.strip()]

        # Desativa o botão temporariamente para evitar cliques duplos
        self.btn_iniciar.config(state="disabled", bg="#4a423d")

        # Cria e inicia a Thread (linha de execução em segundo plano)
        thread = Thread(target=self.executar_scraping, args=(lista_links,))
        thread.daemon = True
        thread.start()

    def extrair_id_video(self, link):
        """Extrai o ID numérico do vídeo TikTok para usar no nome do arquivo."""
        for padrao in (r"/video/(\d+)", r"v/(\d+)"):
            match = re.search(padrao, link)
            if match:
                return match.group(1)
        return None

    def baixar_video_direto(self, url_video, pasta_destino, nome_arquivo):
        """Baixa o MP4 diretamente pela URL (o clique no SnapTik só abre o vídeo no navegador)."""
        caminho = os.path.join(pasta_destino, nome_arquivo)
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Referer": "https://snaptik.app/",
        }

        with requests.get(url_video, headers=headers, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            with open(caminho, "wb") as arquivo:
                for pedaco in resp.iter_content(chunk_size=1024 * 64):
                    if pedaco:
                        arquivo.write(pedaco)

        return caminho

    def executar_scraping(self, links):
        """Onde a mágica do Selenium acontece de forma linear e simples."""
        # Pasta onde este script está salvo (sempre a pasta do projeto)
        diretorio_atual = os.path.dirname(os.path.abspath(__file__))
        os.makedirs(diretorio_atual, exist_ok=True)

        # Configurações do Navegador (Chrome) — só para navegar no SnapTik
        options = webdriver.ChromeOptions()
        options.add_argument("--log-level=3")

        self.atualizar_status("Iniciando o navegador Chrome...", self.accent_color)

        # Inicializa o WebDriver usando o webdriver-manager automaticamente
        servico = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=servico, options=options)

        # Objeto usado para fazer o Selenium esperar elementos carregarem na tela (timeout de 15 segundos)
        wait = WebDriverWait(driver, 15)

        total_links = len(links)
        self.progress["max"] = total_links

        try:
            for index, link in enumerate(links, start=1):
                self.progress["value"] = index - 1
                self.atualizar_status(
                    f"Processando vídeo {index}/{total_links}...",
                    self.accent_color,
                )

                # 1. Abre a página do SnapTik
                driver.get("https://snaptik.app/pt2")

                # 2. Localiza o campo de input pelo ID informado e insere o link do TikTok
                campo_input = wait.until(EC.presence_of_element_located((By.ID, "url")))
                campo_input.clear()
                campo_input.send_keys(link)

                # 3. Localiza e clica no botão principal "Download" usando a classe enviada
                botao_prosseguir = wait.until(
                    EC.element_to_be_clickable((By.CLASS_NAME, "button-go"))
                )
                botao_prosseguir.click()

                # 4. Pega o link direto do vídeo e baixa com Python (clicar só reproduz no navegador)
                try:
                    botao_final = wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a.download-file"))
                    )
                    url_video = botao_final.get_attribute("href")

                    if not url_video or url_video.startswith("javascript"):
                        raise ValueError("Link de download não encontrado no SnapTik")

                    video_id = self.extrair_id_video(link) or str(index)
                    nome_arquivo = f"tiktok_{video_id}.mp4"

                    self.atualizar_status(f"Baixando {nome_arquivo}...", self.accent_color)
                    caminho_salvo = self.baixar_video_direto(
                        url_video, diretorio_atual, nome_arquivo
                    )
                    print(f"Salvo em: {caminho_salvo}")

                except Exception as e:
                    print(f"Erro ao tentar baixar o link {link}: {e}")
                    self.atualizar_status(f"Erro no link {index}. Pulando...", "#e74c3c")
                    time.sleep(3)
                    continue

            self.progress["value"] = total_links
            self.atualizar_status("Automação concluída com sucesso!", "#2ecc71")
            messagebox.showinfo(
                "Sucesso",
                f"Todos os vídeos possíveis foram processados!\n\nPasta de destino:\n{diretorio_atual}",
            )

        except Exception as erro_geral:
            self.atualizar_status("Ocorreu um erro inesperado.", "#e74c3c")
            print(f"Erro geral na automação: {erro_geral}")

        finally:
            # Garante o fechamento correto do navegador ao terminar ou crashar
            driver.quit()
            # Devolve o estado normal ao botão da interface
            self.btn_iniciar.config(state="normal", bg=self.accent_color)


# Ponto de entrada padrão do script Python
if __name__ == "__main__":
    app_janela = Tk()
    app = TikTokDownloaderApp(app_janela)
    app_janela.mainloop()
