import logging, os, time, socket, psutil
from typing import Optional,Literal

from selenium import webdriver
from selenium.common.exceptions import WebDriverException, TimeoutException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support.ui import Select

#  Configuração do logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Configs:
    """Uma classe para armazenar as configurações do WebDriver de forma limpa."""
    def __init__(
        self,
        headless: bool = False,
        user_agent: Optional[str] = None,
        manter_aberto: bool = False,
        profile_path: Optional[str] = None,
        port: Optional[int] = None,
        active_images: bool = False, 
        para_uso: bool = False,
    ) -> None:
        # A atribuição direta já funciona, pois os valores padrão são definidos na assinatura.
        self.headless = headless
        self.user_agent = user_agent
        self.manter_aberto = manter_aberto
        self.profile_path = profile_path
        self.port = port
        self.active_images = active_images
        self.para_uso = para_uso

def is_port_in_use(port: int, timeout: float = 5.0) -> bool:
    """
    Verifica se uma porta local está aberta e escutando, com um timeout customizado.
    Retorna True se a porta estiver aberta, False caso contrário.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        try:
            # Tenta se conectar à porta na máquina local (127.0.0.1)
            s.connect(('127.0.0.1', port))
            return True
        except (socket.timeout, ConnectionRefusedError):
            return False

def configurar_opcoes_chrome(configs: Configs) -> ChromeOptions:
    """Cria e retorna um objeto ChromeOptions com base nas configurações fornecidas."""
    chrome_options = ChromeOptions()

    if configs.manter_aberto or configs.para_uso:
        chrome_options.add_experimental_option("detach", True)

    if configs.profile_path:
        abs_profile_path = os.path.abspath(configs.profile_path)
        chrome_options.add_argument(f"--user-data-dir={abs_profile_path}")
        
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)

    argumentos = []

    if not configs.para_uso: 
        argumentos = [
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--log-level=3",
            "--start-maximized",
            "--disable-infobars",
            "--disable-extensions",
            "--ignore-certificate-errors",
        ]
    
    if configs.port:
         # Adiciona a porta de depuração apenas se for iniciar uma nova sessão que poderá ser conectada depois
        argumentos.append(f"--remote-debugging-port={configs.port}")

    if not configs.headless and not configs.para_uso:
        argumentos.append("--headless")

    if configs.user_agent:
        argumentos.append(f"user-agent={configs.user_agent}")

    for arg in argumentos:
        chrome_options.add_argument(arg)

    # Define a preferência de carregamento de imagens (2=bloquear, 1=permitir)
    prefs = {
        "profile.default_content_setting_values.notifications": 2,
        "profile.default_content_setting_values.popups": 2,
        "profile.managed_default_content_settings.images": 2 if not configs.active_images and not configs.para_uso else 1,
    }
    chrome_options.add_experimental_option("prefs", prefs)

    return chrome_options

class DriverGoogle:
    """Gerencia a criação e conexão com o WebDriver do Chrome."""
    def __init__(self, configs: Configs):
        self.configs = configs
        self.driver: Optional[webdriver.Chrome] = None
        try: 
            self.connect()
        except: 
            logging.error("Deu erro ao iniciar o navegador!")
            raise Exception("Deu erro ao iniciar o navegador!")

    def connect(self) -> None:
        """Tenta se conectar a um navegador existente. Se falhar, cria um novo."""
        # 1. Tenta se conectar a uma sessão existente SE uma porta foi especificada
        if self.configs.port:
            try:
                self.__attach_to_session()
                logging.info(f"Conectado com sucesso à sessão do Chrome na porta {self.configs.port}.")
                return  # Conexão bem-sucedida, não precisa criar um novo driver
            except WebDriverException:
                logging.error(f"Não foi possível conectar na porta {self.configs.port}. Tentando iniciar uma nova instância.")

        # 2. Se não conseguiu conectar (ou se nenhuma porta foi informada), cria uma nova instância
        try:
            logging.info("Iniciando uma nova instância do WebDriver do Chrome...")
            options = configurar_opcoes_chrome(self.configs)
            servico = ChromeService(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=servico, options=options)
            self.driver.get('about:blank')
            logging.info("Nova instância do WebDriver iniciada com sucesso.")
        except WebDriverException as e:
            logging.error(f"Falha crítica ao iniciar o WebDriver: {e}")
            raise Exception(f"Falha crítica ao iniciar o WebDriver: {e}")
    
    def get(self, page:str, new_tab = False):
        if self.driver:
            if new_tab: 
                self.driver.switch_to.new_window('tab')
            self.driver.get(page)

    def click(self, elemento: str, timeout: int = 120, scroll: bool = True, wait_for: Literal['presence', 'visibility', 'clickable'] = 'clickable', dad_element = None):
        if isinstance(elemento, WebElement): 
            elemento.click()
        
        elif isinstance(elemento, str): 
            if self.driver:
                if dad_element: 
                    element = self.find_element(xpath=dad_element, timeout=timeout, scroll=scroll, wait_for=wait_for)
                    if element: 
                        element = self.find_element_within(child_xpath=elemento, parent_element=element)
                        if element: 
                            element.click()
                            return
                        logging.error("Elemento filho não encontrado!")
                        raise Exception("Elemento filho não encontrado!")
                    logging.error("Elemento pai não encontrado!")
                    raise Exception("Elemento pai não encontrado!")
                    
                element = self.find_element(xpath=elemento, timeout=timeout, scroll=scroll, wait_for=wait_for)
                if element: 
                    element.click()
                    return
                logging.error('Elemento não encontrado!')
                raise Exception('Elemento não encontrado!')
        
        logging.error("O elemento deve estar nos padrões!")
        raise Exception("O elemento deve estar nos padrões!")
        
    def write(self, elemento: str, text:str, timeout: int = 120, scroll: bool = False, wait_for: Literal['presence', 'visibility', 'clickable'] = 'presence', dad_element = None):
        if isinstance(elemento, WebElement): 
            elemento.send_keys(str(text))

        elif isinstance(elemento, str): 
            if self.driver:
                if dad_element: 
                    element = self.find_element(xpath=dad_element, timeout=timeout, scroll=scroll, wait_for=wait_for)
                    if element: 
                        element = self.find_element_within(child_xpath=elemento, parent_element=element)
                        if element: 
                            element.send_keys(str(text))
                            return
                        logging.error("Elemento filho não encontrado!")
                        raise Exception("Elemento filho não encontrado!")
                    logging.error("Elemento pai não encontrado!")
                    raise Exception("Elemento pai não encontrado!")
                    
                element = self.find_element(xpath=elemento, timeout=timeout, scroll=scroll, wait_for=wait_for)
                if element: 
                    element.send_keys(str(text))
                    return
                logging.error('Elemento não encontrado!')
                raise Exception('Elemento não encontrado!')
        
        logging.error("O elemento deve estar nos padrões!")
        raise Exception("O elemento deve estar nos padrões!")

    def __attach_to_session(self) -> None:
        if not self.configs.port:
            raise ValueError("A porta de depuração deve ser especificada.")
        
        if not is_port_in_use(self.configs.port, timeout=5.0):
            # Se a porta não responder a tempo, lançamos um erro que o 'except' vai pegar.
            raise WebDriverException(f"Timeout: A porta {self.configs.port} não respondeu em 5.0s.")
        
        
        """Anexa a uma sessão do Chrome existente usando a porta de depuração."""
        chrome_options = ChromeOptions()
        chrome_options.add_experimental_option("debuggerAddress", f"127.0.0.1:{self.configs.port}")
        servico = ChromeService(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=servico, options=chrome_options)
 
    def scroll_to_element(self, element: WebElement) -> WebElement | None:
        """Faz o scroll para um elemento específico."""
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível fazer o scroll.")
            raise Exception("Driver não iniciado. Não é possível fazer o scroll.")

        self.driver.execute_script("arguments[0].scrollIntoView();", element)
        
        time.sleep(0.5)
        return element

    def find_elements(
        self,
        xpath: str,
        timeout: int = 15,
        wait_for: str = 'presence'
    ) -> list[WebElement]:
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível encontrar os elementos.")
            raise Exception("Driver não iniciado. Não é possível encontrar os elementos.")

        try:
            wait = WebDriverWait(self.driver, timeout)
            elementos = []
            
            if wait_for == 'visibility':
                # Espera que PELO MENOS UM dos elementos esteja visível
                elementos = wait.until(EC.visibility_of_all_elements_located((By.XPATH, xpath)))
            else: # 'presence' é o padrão
                # Espera que PELO MENOS UM dos elementos esteja presente no HTML
                elementos = wait.until(EC.presence_of_all_elements_located((By.XPATH, xpath)))
            
            logging.info(f"{len(elementos)} elemento(s) encontrado(s) com a condição '{wait_for}': {xpath}")
            return elementos

        except TimeoutException:
            logging.error(f"Nenhum elemento encontrado com o XPath '{xpath}' dentro de {timeout}s.")
            raise Exception(f"Nenhum elemento encontrado com o XPath '{xpath}' dentro de {timeout}s.")
        except Exception as e:
            logging.error(f"Erro inesperado ao buscar elementos: {e}")
            raise Exception(f"Erro inesperado ao buscar elementos: {e}")

    def find_elements_within(
        self,
        parent_element: WebElement,
        child_xpath: str
    ) -> list[WebElement]:
        if not parent_element:
            logging.error("Elemento pai é inválido. Não é possível buscar os elementos filhos.")
            raise Exception("Elemento pai é inválido. Não é possível buscar os elementos filhos.")
        
        if not child_xpath.startswith('.'):
            logging.error("O XPATH para busca interna deve começar com '.' (ponto) para ser relativo. Ex: './/div'")
            raise Exception("O XPATH para busca interna deve começar com '.' (ponto) para ser relativo. Ex: './/div'")

        try:
            # A busca dentro de um elemento não usa espera explícita, é imediata
            child_elements = parent_element.find_elements(By.XPATH, child_xpath)
            logging.info(f"{len(child_elements)} elemento(s) filho(s) encontrado(s) dentro do pai: {child_xpath}")
            return child_elements
        except Exception as e:
            logging.error(f"Erro inesperado ao buscar elementos filhos: {e}")
            raise Exception(f"Erro inesperado ao buscar elementos filhos: {e}")
 
    def find_element(self, xpath: str, timeout: int = 120, scroll: bool = False, wait_for: Literal['presence', 'visibility', 'clickable'] = 'presence') -> Optional[WebElement]:
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível encontrar o elemento.")
            raise Exception("Driver não iniciado. Não é possível encontrar o elemento.")

        try:
            wait = WebDriverWait(self.driver, timeout)
            elemento = None
            
            if wait_for == 'visibility':
                elemento = wait.until(EC.visibility_of_element_located((By.XPATH, xpath)))
            elif wait_for == 'clickable':
                elemento = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            else: # 'presence' é o padrão
                elemento = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            
            logging.info(f"Elemento encontrado com a condição '{wait_for}': {xpath}")

            if scroll and elemento:
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
                time.sleep(0.5) # Pausa para a rolagem
                logging.info("Rolagem efetuada para o elemento.")

            return elemento

        except TimeoutException:
            logging.error(f"Tempo esgotado ({timeout}s) ao esperar pelo elemento com a condição '{wait_for}': {xpath}")
            raise Exception(f"Tempo esgotado ({timeout}s) ao esperar pelo elemento com a condição '{wait_for}': {xpath}")
        except Exception as e:
            logging.error(f"Erro inesperado ao buscar elemento: {e}")
            raise Exception(f"Erro inesperado ao buscar elemento: {e}")

    def find_element_within(self,parent_element: WebElement,child_xpath: str) -> Optional[WebElement]:
        if not parent_element:
            logging.error("Elemento pai é inválido. Não é possível buscar o elemento filho.")
            raise Exception("Elemento pai é inválido. Não é possível buscar o elemento filho.")
        
        if not child_xpath.startswith('.'):
            logging.error("O XPATH para busca interna deve começar com '.' (ponto) para ser relativo. Ex: './/div'")
            raise Exception("O XPATH para busca interna deve começar com '.' (ponto) para ser relativo. Ex: './/div'")

        try:
            child_element = parent_element.find_element(By.XPATH, child_xpath)
            if self.driver:
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", 
                    child_element
                )
            time.sleep(0.5)
            logging.info(f"Elemento filho encontrado dentro do pai: {child_xpath}")
            return child_element
        except Exception: # NoSuchElementException
            logging.error(f"Não foi possível encontrar o elemento filho com XPATH: {child_xpath}")
            raise Exception(f"Não foi possível encontrar o elemento filho com XPATH: {child_xpath}")

    def alter_tab(self, tab_index: int) -> bool:
        """
        Muda o foco do driver para uma aba específica usando seu índice numérico.

        Args:
            tab_index (int): O índice da aba para a qual mudar (0 para a primeira, 1 para a segunda, etc.).

        Returns:
            bool: True se a troca foi bem-sucedida, False caso contrário.
        """
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível trocar de aba.")
            raise Exception("Driver não iniciado. Não é possível trocar de aba.")

        # Pega a lista de todas as abas abertas
        all_tabs = self.driver.window_handles
        
        # Verifica se o índice solicitado é válido
        if 0 <= tab_index < len(all_tabs):
            try:
                target_tab = all_tabs[tab_index]
                self.driver.switch_to.window(target_tab)
                time.sleep(0.5)
                logging.info(f"Foco alterado para a aba de índice {tab_index} (Título: '{self.driver.title}').")
                return True
            except Exception as e:
                logging.error(f"Ocorreu um erro inesperado ao tentar mudar para a aba de índice {tab_index}: {e}")
                raise Exception(f"Ocorreu um erro inesperado ao tentar mudar para a aba de índice {tab_index}: {e}")
        else:
            logging.error(f"Índice de aba inválido: {tab_index}. Existem apenas {len(all_tabs)} abas abertas (índices 0 a {len(all_tabs) - 1}).")
            raise Exception(f"Índice de aba inválido: {tab_index}. Existem apenas {len(all_tabs)} abas abertas (índices 0 a {len(all_tabs) - 1}).")

    def click_or_execute_js(self, xpath: str, js_script: Optional[str] = None, timeout: int = 10) -> bool:
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível executar a ação.")
            raise Exception("Driver não iniciado. Não é possível executar a ação.")

        try:
            logging.info(f"Tentando clique padrão no elemento: {xpath}")
            element_to_click = self.find_element(xpath, timeout=timeout, scroll=True, wait_for='clickable')
            
            if element_to_click:
                element_to_click.click()
                logging.info("Clique padrão executado com sucesso.")
                return True
            else:
                logging.warning("Elemento não encontrado para o clique padrão.")
        except Exception as e:
            logging.warning(f"O clique padrão falhou ({type(e).__name__}). Verificando fallback com JavaScript.")

        if js_script:
            logging.info("Executando fallback com JavaScript...")
            try:
                element_for_js = self.find_element(xpath, timeout=timeout, wait_for='presence')
                
                if element_for_js:
                    self.driver.execute_script(js_script, element_for_js)
                    logging.info("Script JavaScript de fallback executado com sucesso.")
                    return True
                else:
                    logging.error(f"Elemento não encontrado nem para a execução do script JS: {xpath}")
                    raise Exception(f"Elemento não encontrado nem para a execução do script JS: {xpath}")
            
            except Exception as e:
                logging.error(f"A execução do script JavaScript de fallback também falhou: {e}")
                raise Exception(f"A execução do script JavaScript de fallback também falhou: {e}")

        logging.error(f"Ação no elemento {xpath} falhou. O clique não funcionou e nenhum script JS de fallback foi executado com sucesso.")
        raise Exception(f"Ação no elemento {xpath} falhou. O clique não funcionou e nenhum script JS de fallback foi executado com sucesso.")

    def close_tab(self, tab_index: int) -> bool:
        """
        Fecha uma aba específica usando seu índice numérico.

        Args:
            tab_index (int): O índice da aba a ser fechada (0 para a primeira, 1 para a segunda, etc.).

        Returns:
            bool: True se a aba foi fechada com sucesso, False caso contrário.
        """
        if not self.driver:
            logging.error("Driver não iniciado. Não é possível fechar a aba.")
            raise Exception("Driver não iniciado. Não é possível fechar a aba.")

        all_tabs = self.driver.window_handles
        num_tabs = len(all_tabs)

        # 1. Valida se o índice da aba existe
        if not (0 <= tab_index < num_tabs):
            logging.error(f"Índice de aba inválido: {tab_index}. Existem {num_tabs} abas abertas.")
            raise Exception(f"Índice de aba inválido: {tab_index}. Existem {num_tabs} abas abertas.")
        
        try:
            target_tab_handle = all_tabs[tab_index]
            
            # 2. Muda o foco para a aba que será fechada
            self.driver.switch_to.window(target_tab_handle)
            title = self.driver.title
            logging.info(f"Fechando a aba de índice {tab_index} (Título: '{title}').")
            
            # 3. Fecha a aba atual
            self.driver.close()

            # 4. Se ainda houver abas abertas, retorna o foco para a primeira
            #    para garantir que o driver permaneça ativo e controlável.
            if num_tabs > 1:
                self.driver.switch_to.window(self.driver.window_handles[0])
                logging.info("Foco retornado para a primeira aba disponível.")
            else:
                logging.info("Última aba foi fechada. O navegador foi encerrado.")

            return True
            
        except Exception as e:
            logging.error(f"Ocorreu um erro inesperado ao fechar a aba de índice {tab_index}: {e}")
            raise Exception(f"Ocorreu um erro inesperado ao fechar a aba de índice {tab_index}: {e}")

    def close(self) -> None:
        if self.driver:
            logging.info("Finalizando o WebDriver do Chrome.")
            self.driver.quit()
            self.driver = None
            
        conexoes = psutil.net_connections()
    
        pid_encontrado = None
        
        porta = self.configs.port
        for conexao in conexoes:
            # Verifica se a conexão está no estado 'LISTEN' e na porta desejada
            if conexao.laddr and conexao.status == psutil.CONN_LISTEN and conexao.laddr.port == porta:
                pid_encontrado = conexao.pid
                print(f"Processo encontrado na porta {porta} com PID: {pid_encontrado}")
                break # Para no primeiro processo encontrado

        if pid_encontrado:
            try:
                # Pega o objeto do processo a partir do PID
                processo = psutil.Process(pid_encontrado)
                
                # Encerra o processo e todos os seus filhos (útil para navegadores)
                for filho in processo.children(recursive=True):
                    print(f"  -> Encerrando processo filho com PID: {filho.pid}")
                    filho.kill() # Encerra o processo filho
                
                print(f"Encerrando processo principal '{processo.name()}' com PID: {pid_encontrado}")
                processo.kill() # Encerra o processo principal
                
                print(f"Processo com PID {pid_encontrado} foi encerrado com sucesso.")
                
            except psutil.NoSuchProcess:
                print(f"O processo com PID {pid_encontrado} não existe mais.")
            except psutil.AccessDenied:
                print(f"Acesso negado. Tente executar o script como administrador/root para encerrar o processo com PID {pid_encontrado}.")
        else:
            print(f"Nenhum processo encontrado escutando na porta {porta}.")

    def select_element_index(self, xpath: str, index: int):
        elemento = self.find_element(xpath, wait_for='visibility', scroll=True,timeout=2)
        if not elemento: 
            logging.error("Elemento para select não existe!")
            raise Exception("Elemento para select não existe!")
        
        elemento = Select(elemento)
        
        try:
            elemento.select_by_index(index)
            logging.info(f"Elemento selecionado com sucesso: {xpath}")
        except Exception as e:
            logging.error(f"Ocorreu um erro ao selecionar o elemento: {e}")
            raise Exception(f"Ocorreu um erro ao selecionar o elemento: {e}")

    def select_element_text(self, xpath: str, text: str):
        elemento = self.find_element(xpath, wait_for='visibility', scroll=True,timeout=2)
        if not elemento: 
            logging.error("Elemento para select não existe!")
            raise Exception("Elemento para select não existe!")
            
        
        elemento = Select(elemento)
        
        try:
            elemento.select_by_visible_text(text)
            logging.info(f"Elemento selecionado com sucesso: {xpath}")
        except Exception as e:
            logging.error(f"Ocorreu um erro ao selecionar o elemento: {e}")
            raise Exception(f"Ocorreu um erro ao selecionar o elemento: {e}")

    def select_element_value(self, xpath: str, value: str):
        elemento = self.find_element(xpath, wait_for='visibility', scroll=True,timeout=2)
        if not elemento: 
            logging.error("Elemento para select não existe!")
            raise Exception("Elemento para select não existe!")
        
        elemento = Select(elemento)
        
        try:
            elemento.select_by_value(value)
            logging.info(f"Elemento selecionado com sucesso: {xpath}")
        except Exception as e:
            logging.error(f"Ocorreu um erro ao selecionar o elemento: {e}")
            raise Exception(f"Ocorreu um erro ao selecionar o elemento: {e}")
        
class Utils:
    """Classe com métodos úteis estáticos para interagir com o navegador."""
    @staticmethod
    def AwaitPressKey():
        from pynput import keyboard
        logging.info("Aguardando comando via tecla: [F2], [F3] ou [F4]...")
        active = None

        def on_press(key):
            nonlocal active
            # A forma correta de parar o listener é retornando False
            if key == keyboard.Key.f2:
                active = 2
                return False
            if key == keyboard.Key.f3:
                active = 3
                return False
            if key == keyboard.Key.f4:
                active = 4
                return False

        # O # type: ignore avisa ao Pylance para não se preocupar com o tipo de retorno 'False'.
        with keyboard.Listener(on_press=on_press) as listener: # type: ignore
            listener.join()
        
        if active:
            logging.info(f"Tecla F{active} pressionada.")
        return active


