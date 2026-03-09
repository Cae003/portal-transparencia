import os, stat, shutil, time, datetime, requests, configparser
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class BTCUScraper:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self.load_config()
        self.driver_edge = self.config.get("CONFIGURACAO", "driver_edge", fallback=None)
        self.headless = self.config.getboolean("CONFIGURACAO", "headless", fallback=True)
        self.pasta_btcu = self.create_download_folder()
        self.driver = None

    # CONFIGURAÇÕES E PREPARAÇÃO
    def load_config(self) -> configparser.ConfigParser:
        """Carrega o arquivo .properties com as configurações."""
        config = configparser.ConfigParser()
        config.read(self.config_path, encoding="utf-8")
        return config

    def setup_driver(self):
        """Configura e retorna o driver do Edge sem mostrar logs de DevTools."""
        options = Options()
        options.add_argument("--start-maximized")
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--ignore-ssl-errors")

        # Suprimir logs do DevTools/Chromium
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        options.add_experimental_option('useAutomationExtension', False)

        if not self.driver_edge or not os.path.exists(self.driver_edge):
            raise FileNotFoundError(f"Driver não encontrado no caminho: {self.driver_edge}")

        self.driver = webdriver.Edge(service=Service(self.driver_edge), options=options)

    def create_download_folder(self) -> str:
        """Cria ou recria a pasta de destino para salvar os PDFs, tratando arquivos somente leitura."""
        folder_path = os.path.join(os.path.dirname(__file__), "btcu_PDFs")

        def remove_readonly(func, path, excinfo):
            """Função de callback para remover arquivos somente leitura."""
            os.chmod(path, stat.S_IWRITE)
            func(path)

        # Remove a pasta se existir
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path, onerror=remove_readonly)

        # Cria a pasta limpa
        os.makedirs(folder_path, exist_ok=True)

        return folder_path

    # FUNÇÕES DE DATA
    def get_week_range(self):
        """Retorna a segunda-feira e a data atual (hoje) da semana corrente."""
        hoje = datetime.date.today()
        segunda = hoje - datetime.timedelta(days=hoje.weekday())
        return segunda, hoje

    # FUNÇÃO PRINCIPAL
    def run(self):
        """Executa todo o processo de scraping."""
        self.setup_driver()
        segunda, hoje = self.get_week_range()

        data_inicio_str = segunda.strftime("%Y-%m-%d")
        data_fim_str = hoje.strftime("%Y-%m-%d")
        url = (
            f"https://portal.tcu.gov.br/btcu?"
            f"dataPublicacaoInicial={data_inicio_str}&dataPublicacaoFinal={data_fim_str}"
        )

        print(f"\nAcessando URL: {url}")
        self.driver.get(url)

        # Aguarda o botão "Filtrar" e clica nele
        try:
            wait = WebDriverWait(self.driver, 20)
            botao_filtrar = wait.until(
                EC.element_to_be_clickable(
                    (
                        By.XPATH,
                        "//button[@aria-label='Ação de filtrar' or .//span[normalize-space(text())='Filtrar']]",
                    )
                )
            )
            self.driver.execute_script("arguments[0].click();", botao_filtrar)
            #print("Botão 'Filtrar' clicado com sucesso.")
            time.sleep(2)
        except Exception as e:
            print(f"Não foi possível clicar no botão 'Filtrar': {e}")

        wait = WebDriverWait(self.driver, 20)
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))
            time.sleep(2)
        except Exception:
            print("Não foi possível localizar a tabela de boletins.")

        boletins_links = self.extrair_links()
        #print(f"Lista: \n{boletins_links}")
        self.baixar_boletins(boletins_links)

        self.driver.quit()
        print(f"\nProcesso concluído. PDFs salvos em: {self.pasta_btcu}")

    # EXTRAÇÃO DE LINKS
    def extrair_links(self):
        """Extrai os links, números e cadernos dos boletins disponíveis na página."""
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        boletins_links = []

        for linha in soup.select("table tbody tr"):
            colunas = linha.find_all("td")
            if not colunas:
                continue

            caderno = colunas[0].get_text(strip=True)  # Primeiro <td>
            link_tag = linha.select_one("a[href^='https://btcu.apps.tcu.gov.br/api/obterDocumentoPdf/']")
            if link_tag:
                pdf_url = link_tag["href"]
                numero = link_tag.text.strip().split()[0].replace("/", "_")  # Ex: 209_2025
                boletins_links.append((numero, pdf_url, caderno))

        if not boletins_links:
            print("Nenhum boletim encontrado para o período informado.")
        else:
            print(f"{len(boletins_links)} boletim(ns) encontrado(s). Iniciando download...")

        return boletins_links

    # DOWNLOAD DOS PDFs
    def baixar_boletins(self, boletins_links):
        """Faz o download dos boletins PDF."""
        headers = {"User-Agent": "Mozilla/5.0 (compatible; BTCU-Scraper/1.0)"}

        for idx, (numero, pdf_url, caderno) in enumerate(boletins_links, start=1):
            nome_arquivo = f"{caderno}_{numero}.pdf"
            destino = os.path.join(self.pasta_btcu, nome_arquivo)

            print(f"⬇ Baixando ({idx}/{len(boletins_links)}): {nome_arquivo}")
            try:
                response = requests.get(pdf_url, stream=True, timeout=30, headers=headers)
                if response.status_code == 200 and "application/pdf" in response.headers.get("Content-Type", ""):
                    with open(destino, "wb") as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                else:
                    print(f"Falha ao baixar {pdf_url} (status {response.status_code})")
            except Exception as e:
                print(f"Erro ao salvar {pdf_url}: {e}")

def main():
    # Caminho do arquivo de configuração
    config_path = os.path.join(os.path.dirname(__file__), "..", "..", "portal-transparencia.properties")
    scraper = BTCUScraper(config_path)
    scraper.run()


if __name__ == "__main__":
    main()