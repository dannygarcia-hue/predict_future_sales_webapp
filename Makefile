# Atajos de la webapp. El entorno se asume ya creado:
#
#   conda create -n env_predict_future_sales_webapp python=3.11 -y
#   conda activate env_predict_future_sales_webapp
#   pip install -r requirements.txt

ENTORNO = env_predict_future_sales_webapp
EJECUTAR = conda run -n $(ENTORNO) --no-capture-output

.PHONY: ayuda instalar servir probar lint formato figuras capturas

ayuda:
	@echo "instalar  - instala las dependencias fijadas en requirements.txt"
	@echo "servir    - levanta la webapp en http://localhost:8501"
	@echo "probar    - ejecuta las pruebas"
	@echo "lint      - revisa estilo y formato sin modificar nada"
	@echo "formato   - aplica el formato"
	@echo "figuras   - exporta las graficas a PNG para revisarlas a ojo"
	@echo "capturas  - toma las capturas del entregable 3 (pide API y webapp en marcha)"

instalar:
	$(EJECUTAR) pip install -r requirements.txt

servir:
	$(EJECUTAR) streamlit run app.py

probar:
	$(EJECUTAR) python -m pytest

lint:
	$(EJECUTAR) ruff check .
	$(EJECUTAR) ruff format --check .

formato:
	$(EJECUTAR) ruff format .

figuras:
	$(EJECUTAR) python -m scripts.exportar_figuras

capturas:
	$(EJECUTAR) python -m scripts.capturar $(ARGS)
