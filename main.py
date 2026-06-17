import sys
import os
import subprocess

def run_streamlit():
    """Identifica o executável do Streamlit no ambiente virtual local e inicia o servidor UI."""
    # Caminho padrão no Windows para o Streamlit no .venv
    venv_streamlit = os.path.join(".venv", "Scripts", "streamlit.exe")
    
    # Caminho alternativo para Unix/macOS
    venv_streamlit_unix = os.path.join(".venv", "bin", "streamlit")
    
    app_path = os.path.join("ui", "app.py")
    
    if os.path.exists(venv_streamlit):
        cmd = [venv_streamlit, "run", app_path]
    elif os.path.exists(venv_streamlit_unix):
        cmd = [venv_streamlit_unix, "run", app_path]
    else:
        # Tenta usar o comando streamlit global do sistema
        cmd = ["streamlit", "run", app_path]
        
    print(f"⛪ Iniciando a interface Streamlit em: {' '.join(cmd)}")
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n⛪ Servidor Streamlit encerrado pelo usuário.")
    except FileNotFoundError:
        print("\n❌ Erro: Streamlit não foi encontrado. Por favor, certifique-se de ter instalado as dependências.")
        print("Execute: .venv\\Scripts\\pip install -r requirements.txt")

if __name__ == "__main__":
    run_streamlit()
