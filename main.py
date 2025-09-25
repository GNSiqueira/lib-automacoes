from lib import DriverGoogle, Configs
import os, json
import getenv

PATH_PROFILE = os.path.join(os.getcwd(), ".google")

try: 
    configs_conectar = Configs(port=9222, para_uso=True, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

    driver = DriverGoogle(configs=configs_conectar)
except: 
    print('Deu erro')

def main(): 
    with open('executions.json', 'r', encoding='utf-8') as r:
        execution = json.load(r)
    
    driver.get(execution[0])
    
    for execute in execution[0][1:]:
        driver.get(new_tab=True, page=execute)
        print(execute)
    
    driver.alter_tab(0)
    driver.write(elemento='//*[@id="identifierId"]', text='gabriel272173siqueira@gmail.com')
    driver.click('//*[@id="identifierNext"]/div/button/span[1]')
    driver.write('//*[@id="password"]/div[1]/div/div[1]/input', 'Ga@130927')
    driver.click('//*[@id="passwordNext"]/div/button/span')
    
    driver.alter_tab(1)
    driver.write('//*[@id="login_field"]', 'GNSiqueira')
    driver.write('//*[@id="password"]', 'Ga@13270930')
    driver.click('/html/body/div[1]/div[3]/main/div/div[2]/form/div[3]/input')
    
    driver.alter_tab(5)
    driver.write('//*[@id="i0116"]', 'gabriel.siqueira22@fatec.sp.gov.br')
    driver.click('//*[@id="idSIButton9"]')
    driver.write('//*[@id="i0118"]', 'Ga@132709')
    driver.click('//*[@id="idSIButton9"]')
    
    

if __name__ == "__main__":
    try: 
        main()
    except Exception as e: 
        print(e)