# SmileCare - Sistema de Gestión de Citas Dentales

## Equipo: Swift Dev
**Integrantes:**
*	OSMEL EDUARDO ROMERO PONCE              - SMTR075425             (Coordinador)
*	ANA GABRIELA MELGAR CERRITOS            - SMTR085025
*	JHOSELYN ESMERALDA GUEVARA HERNÁNDEZ    - SMTR150824
*	JEFFERY ALEJANDRO SARAVIA RIVAS         - SMTR074625

## Logo
![alt text](<static/Logo blanco@1x.png>)

## Descripción del Proyecto
**SmileCare** es una aplicación web desarrollada en Python con Flask y SQLite orientada a clínicas dentales locales. Permite a los pacientes registrarse, consultar servicios y tarifas en una página de inicio pública, agendar citas seleccionando únicamente turnos disponibles dentro del horario de atención, editar y administrar citas mediante control de roles (*Administrador* y *Usuario*), actualizar el estado de las consultas (*Programada*, *Atendida*, *Cancelada*) y generar comprobantes o facturas imprimibles automáticamente.

## Librerías y Versiones
* **Flask** (`3.0.3`) – Micro-framework web para rutas, sesiones, formularios y renderizado de plantillas.
* **Werkzeug** (`3.0.3`) – Utilidades WSGI, cifrado seguro de contraseñas (`generate_password_hash` / `check_password_hash`) y servidor de desarrollo incluido con Flask.
* **Jinja2** (`3.1.4`) – Motor de plantillas HTML dinámico.
* **sqlite3** *(incluida en la librería estándar de Python 3)* – Persistencia relacional local en `smilecare.db`.
* **Bootstrap 5** *(vía CDN)* – Diseño responsivo para vistas públicas, paneles de control y formato de factura imprimible.

## Pasos para la Instalación y Ejecución
1. Clonar el repositorio:
   ```bash
git clone [https://github.com/fefix-web/Programaci-n-3.git](https://github.com/fefix-web/- - Programaci-n-3.git)

-"Ingresar a la carpeta de la aplicación (SmileCare):"

   cd /.../SmileCare

- "Crear el entorno virtual (venv):"

   python -m venv venv

   Activar el entorno virtual:

- "En Windows (CMD):"

venv\Scripts\activate.bat

- "Instalar las dependencias desde requirements.txt:"

pip install -r requirements.txt

- "Ejecutar el sistema:"

python app.py

- "Abrir en el navegador:"

http://127.0.0.1:5000/