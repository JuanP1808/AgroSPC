import sys
import subprocess

def lanzar_app():
    print("Iniciando AgroSPC...")
    print("Por favor, espera un momento mientras se abre en tu navegador.\n")
    
    # Esto ejecuta "python -m streamlit run app.py" usando el ejecutable actual de Python
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])
    except KeyboardInterrupt:
        print("\nAplicación detenida por el usuario.")
    except Exception as e:
        print(f"\nOcurrió un error al intentar lanzar la aplicación: {e}")

if __name__ == "__main__":
    lanzar_app()