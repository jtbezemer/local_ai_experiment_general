.ONESHELL:

#################################################################################
# GLOBALS                                                                       #
#################################################################################
SHELL = /bin/bash
CONDA_PATH = $$(conda info --base)
CONDA_ACTIVATE = . $(CONDA_PATH)/etc/profile.d/conda.sh ; conda activate ; conda activate
CONDA_ENV_NAME = lokaleaiexperimentgeneral
AZURE_ENV_NAME = azureml_py310_sdkv2

#################################################################################
# PROJECT RULES                                                                 #
#################################################################################
.PHONY: raw 

## Trains model, prints accuracy
model: src/lokaleaiusecases/example.py 
	@echo "Training Naive Bayesian Classifier..."
	@$(CONDA_ACTIVATE) $(CONDA_ENV_NAME)
	@python -m lokaleaiusecases.example


## Downloads raw data
raw: 
	$(MAKE) data/raw/raw.csv
data/raw/raw.csv: src/lokaleaiusecases/data.py
	@echo "Downloading raw data..."
	@$(CONDA_ACTIVATE) $(CONDA_ENV_NAME)
	@python -m lokaleaiusecases.data

#################################################################################
# COMMANDS                                                                      #
#################################################################################

.PHONY: clean setup environment install freeze kernel zen rmenv rmdata docker_context azure_environment

## Build environment, freeze versions, install source, install kernel
setup: 
	@$(MAKE) environment && $(MAKE) freeze && $(MAKE) install && $(MAKE) kernel

## (Re)build conda environment from environment.yaml
environment: environment.yaml
	@echo "Building Environment, this can take a while"
	@conda tos accept --override-channels --channel defaults
	@conda env create -f environment.yaml --yes

## Install project source in environment
install: pyproject.toml
	@echo "Installing project source in environment"
	@$(CONDA_ACTIVATE) $(CONDA_ENV_NAME)
	@pip install --no-build-isolation --no-deps -e .

## Install ipython kernel
kernel:
	@echo "Installing ipykernel to user"
	@$(CONDA_ACTIVATE) $(CONDA_ENV_NAME)
	@python -m ipykernel install --user --name $(CONDA_ENV_NAME) --display-name $(CONDA_ENV_NAME)

## Update package list in .yaml with currently installed versions
freeze: environment.yaml
	@echo "Freezing environment.yaml with currently installed versions"
	@ENV_NAME=$$(grep '^name:' environment.yaml | awk '{print $$2}'); \
	echo "  Using conda env: $$ENV_NAME"; \
	\
	# Haal conda- en pip-lijsten op
	conda list -n $$ENV_NAME > .conda_list; \
	conda run -n $$ENV_NAME pip freeze > .pip_freeze; \
	\
	# Schrijf header (name + channels) naar tijdelijk bestand
	sed -n '1,/^[[:blank:]]*dependencies[[:blank:]]*:/p' environment.yaml \
		| sed '/^[[:blank:]]*dependencies[[:blank:]]*:/d' \
		> environment.yaml.tmp; \
	echo "dependencies:" >> environment.yaml.tmp; \
	\
	# Verwerk conda-dependencies (alles t/m eerste '- pip:' of einde deps)
	sed -n '/^[[:blank:]]*dependencies[[:blank:]]*:/,/^[[:blank:]]*- pip:[[:blank:]]*$$/p' environment.yaml \
		| sed '1d' \
		| sed '/^[[:blank:]]*- pip:[[:blank:]]*$$/d' \
		| while read dep; do \
			# lege regels overslaan
			[ -z "$$dep" ] && continue; \
			# oorspronkelijke regel zonder leading '- '
			pkg_raw=$$(echo $$dep | sed 's/^[[:blank:]]*-[[:blank:]]*//'); \
			# naam zonder versie/constraints
			pkg=$$(echo $$pkg_raw | cut -d'=' -f1); \
			# zoek versie in conda-list
			ver=$$(grep -E "^$$pkg[[:space:]]" .conda_list | awk '{print $$2}' | head -n1); \
			if [ -n "$$ver" ]; then \
				echo "  - $$pkg=$$ver" >> environment.yaml.tmp; \
			else \
				# niets gevonden: originele regel terugschrijven
				echo "$$dep" >> environment.yaml.tmp; \
			fi; \
		done; \
	\
	# Pip-subsectie uit originele yaml halen
	sed -n '/^[[:blank:]]*dependencies[[:blank:]]*:/,/^[^[:space:]-]/p' environment.yaml \
		| sed -n '/^[[:blank:]]*- pip:[[:blank:]]*$$/,/^[[:blank:]]*[^-[:blank:]]/p' \
		> .pip_block_orig; \
	\
	# Als er een pip-subsectie is, verwerk die
	if grep -q '^[[:blank:]]*- pip:[[:blank:]]*$$' .pip_block_orig; then \
		echo "  - pip:" >> environment.yaml.tmp; \
		grep '^ *-' .pip_block_orig \
			| sed 's/^[[:blank:]]*-\s*//' \
			| grep -vi '^pip:$$' \
			| while read pipdep; do \
			[ -z "$$pipdep" ] && continue; \
			pipname=$$(echo $$pipdep | cut -d'=' -f1 | cut -d'[' -f1 | cut -d'@' -f1 | sed 's/[[:space:]]*$$//'); \
			extras=$$(echo $$pipdep | grep -o '\[.*\]'); \
			pipver=$$(grep -i "^$$pipname==" .pip_freeze | head -n1 | cut -d'=' -f3); \
			if [ -n "$$pipver" ]; then \
				if [ -n "$$extras" ]; then \
					echo "    - $$pipname$$extras==$$pipver" >> environment.yaml.tmp; \
				else \
					echo "    - $$pipname==$$pipver" >> environment.yaml.tmp; \
				fi; \
			else \
				echo "    - $$pipdep" >> environment.yaml.tmp; \
			fi; \
		done; \
	fi; \
	\
	# Opruimen & vervangen
	rm -f .conda_list .pip_freeze .pip_block_orig 2>/dev/null || true; \
	mv environment.yaml.tmp environment.yaml


docker_context: Dockerfile 
	@rm -rf .docker_context
	@echo "Creating .docker_context directory"
	@mkdir -p .docker_context
	@cp Dockerfile .docker_context
	@cp pyproject.toml .docker_context
	@cp environment.yaml .docker_context
	@cp -r src .docker_context
	@cp .env .docker_context
	@if [ -f /usr/local/share/ca-certificates/JST-DOMEINCA3.crt ]; then cp /usr/local/share/ca-certificates/JST-DOMEINCA3.crt .docker_context/JST-DOMEINCA3.crt; fi
	@if [ -f /usr/local/share/ca-certificates/JST-ROOTCA3.crt ]; then cp /usr/local/share/ca-certificates/JST-ROOTCA3.crt .docker_context/JST-ROOTCA3.crt; fi
	@awk ' \
        /^FROM / { print; next } \
		/^WORKDIR / { \
			print; \
			print ""; \
			print "ARG http_proxy"; \
			print "ARG https_proxy"; \
			print "ARG no_proxy"; \
			print ""; \
			print "ENV http_proxy=$$http_proxy"; \
			print "ENV https_proxy=$$https_proxy"; \
			print "ENV no_proxy=$$no_proxy"; \
			print ""; \
			print "COPY JST-ROOTCA3.crt /usr/local/share/ca-certificates/"; \
			print "COPY JST-DOMEINCA3.crt /usr/local/share/ca-certificates/"; \
			print "RUN update-ca-certificates"; \
			print ""; \
			print "ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt"; \
			print "ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt"; \
			next \
		} \
		{ print }' .docker_context/Dockerfile > .docker_context/Dockerfile.tmp && mv .docker_context/Dockerfile.tmp .docker_context/Dockerfile

## Uploads a docker build context to AzureML for creation of the environment
azure_environment: environment.yaml Dockerfile
	@$(MAKE) docker_context
	@$(CONDA_ACTIVATE) $(AZURE_ENV_NAME)
	@python src/azureml/environment.py

# creating a docker container 
docker_build:
	@docker build \
		--build-arg http_proxy=$(http_proxy) \
		--build-arg https_proxy=$(https_proxy) \
		--build-arg no_proxy=$(no_proxy) \
		-t $(CONDA_ENV_NAME) .docker_context

## Removes package versions from environment.yaml
thaw: environment.yaml
	@sed -i 's/=.*$$//' environment.yaml

## Delete all compiled Python files	
clean:
	find . -type f -name "*.py[co]" -delete
	find . -type d -name "__pycache__" -delete

## Remove conda environment
rmenv: 
	@conda remove -n $(CONDA_ENV_NAME) --all

## Remove ALL files in the data directory
rmdata:
	@find data/ -type f -delete

## Print PEP20
zen: 
	@python <<< "import this"
	
#################################################################################
# Self Documenting Commands                                                     #
#################################################################################
.DEFAULT_GOAL := help

# Inspired by <http://marmelab.com/blog/2016/02/29/auto-documented-makefile.html>
# sed script explained:
# /^##/:
# 	* save line in hold space
# 	* purge line
# 	* Loop:
# 		* append newline + line to hold space
# 		* go to next line
# 		* if line starts with doc comment, strip comment character off and loop
# 	* remove target prerequisites
# 	* append hold space (+ newline) to line
# 	* replace newline plus comments by `---`
# 	* print line
# Separate expressions are necessary because labels cannot be delimited by
# semicolon; see <http://stackoverflow.com/a/11799865/1968>
.PHONY: help
help:
	@echo "$$(tput bold)Commands:$$(tput sgr0)"
	@echo
	@sed -n -e "/^## / { \
		h; \
		s/.*//; \
		:doc" \
		-e "H; \
		n; \
		s/^## //; \
		t doc" \
		-e "s/:.*//; \
		G; \
		s/\\n## /---/; \
		s/\\n/ /g; \
		p; \
	}" ${MAKEFILE_LIST} \
	| LC_ALL='C' sort --ignore-case \
	| awk -F '---' \
		-v ncol=$$(tput cols) \
		-v indent=19 \
		-v col_on="$$(tput setaf 6)" \
		-v col_off="$$(tput sgr0)" \
	'{ \
		printf "%s%*s%s ", col_on, -indent, $$1, col_off; \
		n = split($$2, words, " "); \
		line_length = ncol - indent; \
		for (i = 1; i <= n; i++) { \
			line_length -= length(words[i]) + 1; \
			if (line_length <= 0) { \
				line_length = ncol - indent - length(words[i]) - 1; \
				printf "\n%*s ", -indent, " "; \
			} \
			printf "%s ", words[i]; \
		} \
		printf "\n"; \
	}'