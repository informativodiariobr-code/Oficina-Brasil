# OBD Studio Brasil

Scanner OBD-II para adaptadores ELM327 (Bluetooth, Wi-Fi, USB) com painel de medidores, dados ao vivo,
leitura/limpeza de falhas, diagnóstico, relatório HTML, gravação CSV, temas, logos e simulador.

## Gerar o INSTALADOR (Windows)
Dê dois cliques em `build_instalador.bat`: ele gera o .exe e, com o Inno Setup 6 (instalado automaticamente via winget, se faltar), cria `instalador\OBD-Studio-Brasil-Setup.exe` (atalhos, desinstalador, português).

## Gerar só o .exe (Windows)
1. Instale o Python 3.10+ (python.org) marcando "Add Python to PATH" (já inclui o Tkinter).
2. Dê dois cliques em `build_windows.bat`. O executável sai em `dist\OBD-Studio-Brasil.exe`.
   (Para só testar sem gerar o .exe: `executar.bat`.)

## Bluetooth
Pareie o ELM327 no Windows (PIN 1234 ou 0000). Ele cria uma porta COM virtual; no app clique em ↻,
escolha a COM e conecte. Detalhes na aba **Ajuda**. Adaptadores BLE não são suportados nesta versão.

## Veículos e parâmetros
- Catálogo base: 34 montadoras / ~325 modelos vendidos no Brasil (editável por importação).
- Parâmetros padrão (modo 01, 50 PIDs) funcionam em qualquer veículo OBD-II/OBD-BR.
- Dados específicos de fabricante: importe CSV/JSON (aba Veículo > "Exportar modelo CSV" mostra o formato:
  montadora;modelo;ano_inicio;ano_fim;nome;header;comando;formula;unidade;min;max).
  Fórmulas usam A, B, C... como bytes da resposta, ex.: `(A*256+B)/4-40`.
- JSON aceito: lista de parâmetros ou `{"catalogo": {"Marca": ["Modelo"]}, "parametros": [...]}`.

## Logos
- Empresa: aba Configurações > Escolher logo (aparece no topo e nos relatórios).
- Montadoras: coloque `toyota.png`, `volkswagen.png`, `mercedes-benz.png`... na pasta de logos
  (botão "Abrir pasta de logos").

Dados do usuário ficam em `%APPDATA%\OBDStudioBrasil`.

## Sem instalar nada no seu PC (build na nuvem)
O .exe/instalador final já embute o Python: quem instala NÃO precisa de nada. Só quem *gera* o instalador precisa
de ferramentas — e dá para delegar isso ao GitHub:
1. Crie uma conta gratuita em github.com e um repositório novo; envie TODOS os arquivos desta pasta
   (inclusive `.github`).
2. Aba **Actions** > "Gerar instalador Windows" > **Run workflow**.
3. Ao terminar (~5 min), baixe `OBD-Studio-Brasil-Setup` em *Artifacts*, extraia o zip e use o Setup.exe.

## Compatibilidade com Windows 7
O build usa **Python 3.8** e **PyInstaller 5.13.2** (últimas versões que geram programas para Windows 7 SP1).
Não atualize `python-version` no workflow nem os pacotes de `requirements.txt` além disso, senão o
programa volta a falhar no Windows 7 (erro `api-ms-win-core-path-l1-1-0.dll`). O instalador gerado é de 64 bits.

## Bluetooth LE (BLE)
Adaptadores ELM327 que funcionam no celular mas não criam porta COM no Windows são BLE. Use o tipo
"Bluetooth LE (Windows 10/11)", clique em "Buscar adaptadores" e escolha o seu (sem parear antes; feche o app do
celular). Não funciona no Windows 7. A biblioteca `bleak==0.21.1` é a última compatível com Python 3.8.

## Versão 1.1.0 - visual e personalização
- Visual inspirado no iOS: ícones coloridos, botões arredondados com efeito, cartões, temas "iOS Escuro/Claro".
- Painéis: Clássico, Esportivo, Digital e Minimalista, em 3 tamanhos; escolha os indicadores em Configurações.
- Aba Combustível: nível, litros, autonomia, etanol %, tipo de combustível (ECU ou estimado pela sonda lambda), mistura.
- Aba Falhas: botões coloridos, temperatura externa, pressão do coletor, vácuo e sobrealimentação.
- Aba Desenvolvedor (última aba): crédito da Dallegrave Tecnologia e Informática.
- O workflow oficial é `.github/workflows/main.yml` (gera Setup e .exe portátil) - mantenha-o nas próximas versões.
