"""Display names and message catalogue for the RS Reader desktop app."""

LANGUAGES = {"es": "Español", "en": "English", "pt-BR": "Português (Brasil)"}

# Spanish source text maps to English and Brazilian Portuguese.
MESSAGES = {
    'Explora y organiza archivos de medios Linux desde Windows': (
        'Explore and organize files on Linux media from Windows',
        'Explore e organize arquivos de mídias Linux no Windows',
    ),
    'Claro': (
        'Light',
        'Claro',
    ),
    'Oscuro': (
        'Dark',
        'Escuro',
    ),
    'Sepia': (
        'Sepia',
        'Sépia',
    ),
    'Abrir imagen…': (
        'Open image…',
        'Abrir imagem…',
    ),
    'Actualizar discos': (
        'Refresh disks',
        'Atualizar discos',
    ),
    '(sin discos)': (
        '(no disks)',
        '(sem discos)',
    ),
    'Abrir disco…': (
        'Open disk…',
        'Abrir disco…',
    ),
    'Crear muestras': (
        'Create samples',
        'Criar amostras',
    ),
    'Ningún medio abierto · abre un archivo .img/.dd o selecciona un disco USB': (
        'No media open · open an .img/.dd file or select a USB disk',
        'Nenhuma mídia aberta · abra um arquivo .img/.dd ou selecione um disco USB',
    ),
    'Particiones': (
        'Partitions',
        'Partições',
    ),
    'Selecciona una partición para ver su contenido': (
        'Select a partition to view its contents',
        'Selecione uma partição para ver seu conteúdo',
    ),
    'Tabla': (
        'Table',
        'Tabela',
    ),
    'Sistema': (
        'Filesystem',
        'Sistema',
    ),
    'Etiqueta': (
        'Label',
        'Rótulo',
    ),
    'Tamaño': (
        'Size',
        'Tamanho',
    ),
    'Tipo': (
        'Type',
        'Tipo',
    ),
    'Archivos': (
        'Files',
        'Arquivos',
    ),
    'Raíz': (
        'Root',
        'Raiz',
    ),
    'Subir': (
        'Up',
        'Subir',
    ),
    'Agregar archivos…': (
        'Add files…',
        'Adicionar arquivos…',
    ),
    'Extraer carpeta': (
        'Extract folder',
        'Extrair pasta',
    ),
    'Extraer selección': (
        'Extract selection',
        'Extrair seleção',
    ),
    'Directorio: /': (
        'Directory: /',
        'Diretório: /',
    ),
    'Nombre': (
        'Name',
        'Nome',
    ),
    'Listo · abre una imagen o un disco USB para comenzar': (
        'Ready · open an image or a USB disk to begin',
        'Pronto · abra uma imagem ou um disco USB para começar',
    ),
    'Continuar': (
        'Continue',
        'Continuar',
    ),
    'Cancelar': (
        'Cancel',
        'Cancelar',
    ),
    'Entendido': (
        'OK',
        'Entendi',
    ),
    'Abrir': (
        'Open',
        'Abrir',
    ),
    'Detección USB automática no disponible; usa Actualizar discos.': (
        'Automatic USB detection is unavailable. Use Refresh disks.',
        'A detecção automática de USB está indisponível. Use Atualizar discos.',
    ),
    'Buscando unidades USB…': (
        'Looking for USB drives…',
        'Procurando unidades USB…',
    ),
    'No se pudieron listar las unidades USB: {0}': (
        'Could not list USB drives: {0}',
        'Não foi possível listar as unidades USB: {0}',
    ),
    '(error al buscar USB)': (
        '(USB scan failed)',
        '(erro ao procurar USB)',
    ),
    '(ninguna unidad USB detectada)': (
        '(no USB drives found)',
        '(nenhuma unidade USB detectada)',
    ),
    'USB conectada; esperando a que Windows la termine de reconocer…': (
        'USB connected. Waiting for Windows to recognize it…',
        'USB conectado. Aguardando o reconhecimento pelo Windows…',
    ),
    'USB desconectada. La lista de unidades se actualizó.': (
        'USB disconnected. The drive list was updated.',
        'USB desconectado. A lista de unidades foi atualizada.',
    ),
    'Hubo un cambio en los dispositivos USB, pero no se detectaron discos nuevos.': (
        'A USB device changed, but no new drives were found.',
        'Houve uma alteração nos dispositivos USB, mas nenhuma unidade nova foi detectada.',
    ),
    'No se detectaron unidades USB. El disco interno queda oculto por seguridad.': (
        'No USB drives found. Internal disks are hidden for safety.',
        'Nenhuma unidade USB detectada. Discos internos ficam ocultos por segurança.',
    ),
    '(selecciona una unidad USB)': (
        '(select a USB drive)',
        '(selecione uma unidade USB)',
    ),
    'USB detectada. Lista actualizada con {0} unidad(es); selecciona una para abrirla.': (
        'USB connected. The list now shows {0} drive(s). Select one to open it.',
        'USB conectado. A lista agora mostra {0} unidade(s). Selecione uma para abrir.',
    ),
    'USB desconectada. Lista actualizada: {0} unidad(es) disponible(s).': (
        'USB disconnected. The list now shows {0} available drive(s).',
        'USB desconectado. A lista agora mostra {0} unidade(s) disponível(is).',
    ),
    'Lista de unidades USB actualizada: {0} unidad(es).': (
        'USB drive list updated: {0} drive(s).',
        'Lista de unidades USB atualizada: {0} unidade(s).',
    ),
    '{0} unidad(es) USB detectada(s). Selecciona una para abrirla.': (
        'Found {0} USB drive(s). Select one to open it.',
        '{0} unidade(s) USB detectada(s). Selecione uma para abrir.',
    ),
    'Abrir imagen de disco (solo lectura)': (
        'Open disk image (read-only)',
        'Abrir imagem de disco (somente leitura)',
    ),
    'Imágenes de disco': (
        'Disk images',
        'Imagens de disco',
    ),
    'Todos': (
        'All files',
        'Todos os arquivos',
    ),
    'No hay disco seleccionado.': (
        'No disk selected.',
        'Nenhum disco selecionado.',
    ),
    'Se abrirá {0} en SOLO LECTURA.\n\nWindows pedirá permiso de administrador para acceder al disco.\nAbrirlo no modifica datos. La copia a EEROMS se confirma por separado.': (
        '{0} will be opened in READ-ONLY mode.\n\nWindows will request administrator access to the disk.\nOpening it does not change any data. Copying to EEROMS requires separate confirmation.',
        '{0} será aberto em modo SOMENTE LEITURA.\n\nO Windows solicitará permissão de administrador para acessar o disco.\nAbrir o disco não altera os dados. A cópia para EEROMS exige confirmação separada.',
    ),
    'No se pudo solicitar el permiso de administrador.': (
        'Could not request administrator access.',
        'Não foi possível solicitar permissão de administrador.',
    ),
    'Espera a que termine la escritura actual antes de abrir otro medio.': (
        'Wait for the current write to finish before opening another device.',
        'Aguarde a gravação atual terminar antes de abrir outra mídia.',
    ),
    'Abriendo {0}…': (
        'Opening {0}…',
        'Abrindo {0}…',
    ),
    'Abriendo el disco y leyendo sus particiones…': (
        'Opening disk and reading its partitions…',
        'Abrindo o disco e lendo suas partições…',
    ),
    'No se pudo abrir:\n{0}': (
        'Could not open:\n{0}',
        'Não foi possível abrir:\n{0}',
    ),
    'Error al abrir.': (
        'Could not open media.',
        'Erro ao abrir a mídia.',
    ),
    '{0}   ·   Tabla {1}   ·   {2}': (
        '{0}   ·   {1} partition table   ·   {2}',
        '{0}   ·   Tabela {1}   ·   {2}',
    ),
    'Sin notas de tabla.': (
        'No partition table notes.',
        'Sem observações sobre a tabela de partições.',
    ),
    'Disk GUID: {0}\n': (
        'Disk GUID: {0}\n',
        'GUID do disco: {0}\n',
    ),
    '{0} partición(es) detectadas · selecciona ext o FAT para explorar archivos': (
        'Found {0} partition(s) · select ext or FAT to browse files',
        '{0} partição(ões) detectada(s) · selecione ext ou FAT para navegar pelos arquivos',
    ),
    'Partición {0}  {1}': (
        'Partition {0}  {1}',
        'Partição {0}  {1}',
    ),
    'Offset {0} ({1})  tamaño {2} ({3})': (
        'Offset {0} ({1})  size {2} ({3})',
        'Offset {0} ({1})  tamanho {2} ({3})',
    ),
    'Tipo {0}  {1}': (
        'Type {0}  {1}',
        'Tipo {0}  {1}',
    ),
    'Sistema de archivos: {0}': (
        'Filesystem: {0}',
        'Sistema de arquivos: {0}',
    ),
    'Etiqueta: {0}': (
        'Label: {0}',
        'Rótulo: {0}',
    ),
    'GUID partición: {0}': (
        'Partition GUID: {0}',
        'GUID da partição: {0}',
    ),
    'Arrancable (bit activo MBR)': (
        'Bootable (MBR active flag)',
        'Inicializável (indicador ativo do MBR)',
    ),
    'Leyendo la partición {0}…': (
        'Reading partition {0}…',
        'Lendo a partição {0}…',
    ),
    'No se pudo leer la partición:\n\n{0}': (
        'Could not read the partition:\n\n{0}',
        'Não foi possível ler a partição:\n\n{0}',
    ),
    'Error al leer la partición.': (
        'Could not read partition.',
        'Erro ao ler a partição.',
    ),
    'Explorando {0} · partición {1} · doble clic en una carpeta para entrar': (
        'Browsing {0} · partition {1} · double-click to open a folder',
        'Navegando em {0} · partição {1} · clique duas vezes para abrir uma pasta',
    ),
    'Directorio: (no navegable)': (
        'Directory: (unavailable)',
        'Diretório: (indisponível)',
    ),
    'Detectado {0}: no se puede recorrer esta partición.': (
        'Detected {0}: this partition cannot be browsed.',
        'Detectado {0}: não é possível navegar nesta partição.',
    ),
    'Windows no ha asignado una letra a EEROMS.\n\n¿Quieres asignarle una letra libre para habilitar copiar y eliminar archivos? Esto monta la partición con Windows; no la formatea ni cambia sus datos.': (
        'Windows has not assigned a drive letter to EEROMS.\n\nAssign an available letter to enable copying and deleting files? Windows will mount the partition without formatting it or changing its files.',
        'O Windows não atribuiu uma letra de unidade a EEROMS.\n\nDeseja atribuir uma letra disponível para permitir copiar e excluir arquivos? O Windows montará a partição sem formatá-la ou alterar seus arquivos.',
    ),
    'Asignar letra': (
        'Assign drive letter',
        'Atribuir letra',
    ),
    'EEROMS sigue en solo lectura. Confirma el montaje para habilitar cambios.': (
        'EEROMS is still read-only. Confirm mounting to enable changes.',
        'EEROMS continua em modo somente leitura. Confirme a montagem para habilitar alterações.',
    ),
    'Asignando una letra libre a EEROMS…': (
        'Assigning an available drive letter to EEROMS…',
        'Atribuindo uma letra de unidade disponível a EEROMS…',
    ),
    'Windows no devolvió una letra de unidad válida.': (
        'Windows did not return a valid drive letter.',
        'O Windows não retornou uma letra de unidade válida.',
    ),
    'No se pudo montar EEROMS:\n\n{0}': (
        'Could not mount EEROMS:\n\n{0}',
        'Não foi possível montar EEROMS:\n\n{0}',
    ),
    'No se pudo montar EEROMS. Revisa permisos y Administrador de discos.': (
        'Could not mount EEROMS. Check permissions and Disk Management.',
        'Não foi possível montar EEROMS. Verifique as permissões e o Gerenciamento de Disco.',
    ),
    'EEROMS lista en {0}: arrastra archivos o usa Ctrl+V; clic derecho elimina.': (
        'EEROMS ready at {0}: drag files or press Ctrl+V. Right-click to delete.',
        'EEROMS pronta em {0}: arraste arquivos ou pressione Ctrl+V. Clique com o botão direito para excluir.',
    ),
    'EEROMS lista en {0}: usa Agregar archivos… o Ctrl+V; clic derecho elimina. Windows bloquea el arrastre en modo administrador.': (
        'EEROMS ready at {0}: use Add files or Ctrl+V. Right-click to delete. Windows blocks drag-and-drop in administrator mode.',
        'EEROMS pronta em {0}: use Adicionar arquivos ou Ctrl+V. Clique com o botão direito para excluir. O Windows bloqueia o arraste no modo administrador.',
    ),
    'Directorio:  {0}   ·   {1} elemento(s)': (
        'Directory:  {0}   ·   {1} item(s)',
        'Diretório:  {0}   ·   {1} item(ns)',
    ),
    'No se pudieron leer los archivos arrastrados:\n{0}': (
        'Could not read the dropped files:\n{0}',
        'Não foi possível ler os arquivos arrastados:\n{0}',
    ),
    'El portapapeles esta ocupado. Intenta pegar de nuevo.': (
        'The clipboard is busy. Try pasting again.',
        'A área de transferência está ocupada. Tente colar novamente.',
    ),
    'Copia primero uno o varios archivos en el Explorador de Windows y luego usa Ctrl+V aqui.': (
        'Copy one or more files in File Explorer first, then press Ctrl+V here.',
        'Copie um ou mais arquivos no Explorador de Arquivos e pressione Ctrl+V aqui.',
    ),
    'Eliminar archivo(s)…': (
        'Delete file(s)…',
        'Excluir arquivo(s)…',
    ),
    'Eliminar {0} archivo(s)…': (
        'Delete {0} file(s)…',
        'Excluir {0} arquivo(s)…',
    ),
    'Uno o varios elementos seleccionados ya no aparecen en esta carpeta.': (
        'One or more selected items are no longer in this folder.',
        'Um ou mais itens selecionados já não estão nesta pasta.',
    ),
    '\n… y {0} más': (
        '\n… and {0} more',
        '\n… e mais {0}',
    ),
    'Por seguridad, desde este menú solo se eliminan archivos. Quita las carpetas de la selección:\n\n{0}': (
        'This menu deletes files only. Deselect these folders first:\n\n{0}',
        'Este menu exclui apenas arquivos. Remova estas pastas da seleção:\n\n{0}',
    ),
    '¿Eliminar {0} archivo(s) de EEROMS?\n\n{1}\n\nEsta acción no se puede deshacer.': (
        'Delete {0} file(s) from EEROMS?\n\n{1}\n\nThis action cannot be undone.',
        'Excluir {0} arquivo(s) de EEROMS?\n\n{1}\n\nEsta ação não pode ser desfeita.',
    ),
    'La ruta no es válida: {0}': (
        'Invalid path: {0}',
        'Caminho inválido: {0}',
    ),
    'La ruta sale de EEROMS: {0}': (
        'Path is outside EEROMS: {0}',
        'O caminho está fora de EEROMS: {0}',
    ),
    'No se puede eliminar el archivo:\n{0}': (
        'Could not delete the file:\n{0}',
        'Não foi possível excluir o arquivo:\n{0}',
    ),
    'Eliminando {0} archivo(s) de EEROMS…': (
        'Deleting {0} file(s) from EEROMS…',
        'Excluindo {0} arquivo(s) de EEROMS…',
    ),
    'Eliminando {0} archivo(s)…': (
        'Deleting {0} file(s)…',
        'Excluindo {0} arquivo(s)…',
    ),
    'Actualizando la lista de archivos…': (
        'Refreshing the file list…',
        'Atualizando a lista de arquivos…',
    ),
    'No se pudo reabrir el disco: {0}': (
        'Could not reopen the disk: {0}',
        'Não foi possível reabrir o disco: {0}',
    ),
    '\n… y {0} error(es) más': (
        '\n… and {0} more error(s)',
        '\n… e mais {0} erro(s)',
    ),
    'Se eliminaron {0} de {1} archivo(s).\n\n{2}': (
        'Deleted {0} of {1} file(s).\n\n{2}',
        '{0} de {1} arquivo(s) excluído(s).\n\n{2}',
    ),
    'Eliminación parcial: {0}/{1} archivo(s).': (
        'Partial deletion: {0}/{1} file(s).',
        'Exclusão parcial: {0}/{1} arquivo(s).',
    ),
    'Eliminados {0} archivo(s) de EEROMS.': (
        'Deleted {0} file(s) from EEROMS.',
        '{0} arquivo(s) excluído(s) de EEROMS.',
    ),
    'Carpeta de destino (se escribe aquí, no en el disco origen)': (
        'Choose the destination folder on Windows',
        'Escolha a pasta de destino no Windows',
    ),
    'Selecciona un archivo o carpeta en el listado.': (
        'Select a file or folder in the list.',
        'Selecione um arquivo ou uma pasta na lista.',
    ),
    'Abre un medio y selecciona una particion compatible.': (
        'Open a device or image and select a compatible partition.',
        'Abra uma mídia e selecione uma partição compatível.',
    ),
    'La copia a una tarjeta fisica esta limitada a la particion FAT32 etiquetada EEROMS.': (
        'Copying to a physical card is limited to the FAT32 partition labeled EEROMS.',
        'A cópia para um cartão físico está limitada à partição FAT32 com o rótulo EEROMS.',
    ),
    'Windows no monto esta particion FAT32. Vuelve a seleccionar EEROMS y acepta asignarle una letra libre.': (
        'Windows did not mount this FAT32 partition. Select EEROMS again and assign an available drive letter.',
        'O Windows não montou esta partição FAT32. Selecione EEROMS novamente e atribua uma letra de unidade disponível.',
    ),
    'La ruta de destino sale de la particion.': (
        'The destination is outside the partition.',
        'O destino está fora da partição.',
    ),
    'La carpeta actual no esta disponible en la unidad FAT32 montada.': (
        'The current folder is not available on the mounted FAT32 drive.',
        'A pasta atual não está disponível na unidade FAT32 montada.',
    ),
    'No se puede usar la carpeta de destino:\n{0}': (
        'Could not use the destination folder:\n{0}',
        'Não foi possível usar a pasta de destino:\n{0}',
    ),
    'No esta compilado el puente nativo. Consulta native/README.md.': (
        'The native bridge is not built. See native/README.md.',
        'A ponte nativa não foi compilada. Consulte native/README.md.',
    ),
    'En imagenes solo se admite escritura ext2/3/4 por ahora.': (
        'Writing to images is currently limited to ext2/3/4.',
        'A gravação em imagens está limitada a ext2/3/4.',
    ),
    'Esta particion queda protegida contra escritura:\n\n{0}': (
        'This partition is write-protected:\n\n{0}',
        'Esta partição está protegida contra gravação:\n\n{0}',
    ),
    'Selecciona los juegos o archivos que quieres copiar': (
        'Select the games or files to copy',
        'Selecione os jogos ou arquivos para copiar',
    ),
    'Arrastra o pega archivos, no carpetas.\n\n': (
        'Drag or paste files only.\n\n',
        'Arraste ou cole apenas arquivos.\n\n',
    ),
    'La seleccion tiene nombres repetidos. No se copiara ningun archivo.': (
        'The selection contains duplicate names. No files will be copied.',
        'A seleção tem nomes repetidos. Nenhum arquivo será copiado.',
    ),
    '\n... y {0} mas': (
        '\n… and {0} more',
        '\n… e mais {0}',
    ),
    'Ya existen estos nombres en la carpeta:\n\n{0}\n\nNo se reemplazan archivos.': (
        'These names already exist in the folder:\n\n{0}\n\nExisting files will be kept.',
        'Estes nomes já existem na pasta:\n\n{0}\n\nOs arquivos existentes serão preservados.',
    ),
    'FAT32 no admite archivos individuales de mas de 4 GiB:\n\n': (
        'FAT32 does not support individual files larger than 4 GiB:\n\n',
        'FAT32 não aceita arquivos individuais maiores que 4 GiB:\n\n',
    ),
    'No hay espacio suficiente en EEROMS.\n\nNecesario: {0}\nDisponible: {1}': (
        'Not enough space in EEROMS.\n\nRequired: {0}\nAvailable: {1}',
        'Espaço insuficiente em EEROMS.\n\nNecessário: {0}\nDisponível: {1}',
    ),
    'USB: {0}\nParticion: {1} - {2} (FAT32)\nDestino: {3}\nUnidad montada: {4}': (
        'USB: {0}\nPartition: {1} - {2} (FAT32)\nDestination: {3}\nMounted drive: {4}',
        'USB: {0}\nPartição: {1} - {2} (FAT32)\nDestino: {3}\nUnidade montada: {4}',
    ),
    'Se copiaran los archivos mediante el controlador FAT32 de Windows.': (
        'Windows will copy the files using its FAT32 driver.',
        'O Windows copiará os arquivos usando o driver FAT32.',
    ),
    'Imagen: {0}\nParticion: {1} - {2} ({3})\nDestino: {4}': (
        'Image: {0}\nPartition: {1} - {2} ({3})\nDestination: {4}',
        'Imagem: {0}\nPartição: {1} - {2} ({3})\nDestino: {4}',
    ),
    'Se escribiran datos en una imagen de disco Linux. Trabaja sobre una copia.': (
        'Data will be written to a Linux disk image. Work on a copy.',
        'Os dados serão gravados em uma imagem de disco Linux. Trabalhe com uma cópia.',
    ),
    '{0}\n\n{1}\nArchivos: {2} - tamano total: {3}\n\nNo se reemplazaran archivos existentes. Confirmas la copia?': (
        '{0}\n\n{1}\nFiles: {2} · total size: {3}\n\nExisting files will be kept. Copy the files?',
        '{0}\n\n{1}\nArquivos: {2} · tamanho total: {3}\n\nOs arquivos existentes serão preservados. Deseja copiar?',
    ),
    'Copiando {0} archivo(s) a {1}...': (
        'Copying {0} file(s) to {1}…',
        'Copiando {0} arquivo(s) para {1}…',
    ),
    'Copiando {0} archivo(s)…': (
        'Copying {0} file(s)…',
        'Copiando {0} arquivo(s)…',
    ),
    'Se copiaron {0}/{1} archivos, pero no se pudo reabrir el medio: {2}': (
        'Copied {0}/{1} files, but could not reopen the media: {2}',
        '{0}/{1} arquivos copiados, mas não foi possível reabrir a mídia: {2}',
    ),
    'Copiados {0} de {1} archivos.\n\n{2}': (
        'Copied {0} of {1} files.\n\n{2}',
        '{0} de {1} arquivos copiados.\n\n{2}',
    ),
    'Copia parcial: {0}/{1} archivo(s)': (
        'Partial copy: {0}/{1} file(s)',
        'Cópia parcial: {0}/{1} arquivo(s)',
    ),
    'Copiados {0} archivo(s) a {1} en particion {2}': (
        'Copied {0} file(s) to {1} on partition {2}',
        '{0} arquivo(s) copiado(s) para {1} na partição {2}',
    ),
    'Listo: {0} archivo(s) copiados en {1}.': (
        'Done: {0} file(s) copied to {1}.',
        'Pronto: {0} arquivo(s) copiado(s) para {1}.',
    ),
    'Extrayendo {0} → {1}…': (
        'Extracting {0} → {1}…',
        'Extraindo {0} → {1}…',
    ),
    'Extrayendo {0}…': (
        'Extracting {0}…',
        'Extraindo {0}…',
    ),
    'Error al extraer.': (
        'Extraction failed.',
        'Erro na extração.',
    ),
    'Extraídos {0} elemento(s) en {1}': (
        'Extracted {0} item(s) to {1}',
        '{0} item(ns) extraído(s) para {1}',
    ),
    'Listo: {0} elemento(s) copiados a\n{1}': (
        'Done: {0} item(s) copied to\n{1}',
        'Pronto: {0} item(ns) copiado(s) para\n{1}',
    ),
    'Dónde guardar imágenes de prueba': (
        'Where to save the sample images',
        'Onde salvar as imagens de exemplo',
    ),
    'Creadas {0} y {1}': (
        'Created {0} and {1}',
        '{0} e {1} criados',
    ),
    'Muestras creadas:\n{0}\n{1}\n\n¿Abrir la MBR?': (
        'Created sample images:\n{0}\n{1}\n\nOpen the MBR image?',
        'Imagens de exemplo criadas:\n{0}\n{1}\n\nAbrir a imagem MBR?',
    ),
    'Espera a que termine la operación antes de cerrar…': (
        'Wait for the operation to finish before closing…',
        'Aguarde a operação terminar antes de fechar…',
    ),
    'Idioma': (
        'Language',
        'Idioma',
    ),
    'Idioma actualizado.': (
        'Language updated.',
        'Idioma atualizado.',
    ),
    'ORIGEN PROTEGIDO · escritura con confirmación': (
        'SOURCE PROTECTED · writes require confirmation',
        'ORIGEM PROTEGIDA · gravação com confirmação',
    ),
    'desconocido': (
        'unknown',
        'desconhecido',
    ),
    'Nombre FAT no válido para extraer en Windows: {0}': (
        'FAT name cannot be extracted on Windows: {0}',
        'Nome FAT inválido para extração no Windows: {0}',
    ),
    'La carpeta FAT contiene un ciclo.': (
        'The FAT directory contains a cycle.',
        'A pasta FAT contém um ciclo.',
    ),
    'El destino ya existe: {0}': (
        'The destination already exists: {0}',
        'O destino já existe: {0}',
    ),
}


def translate(language: str, source: str, *values: object) -> str:
    if language != "es":
        entry = MESSAGES.get(source)
        if entry is not None:
            source = entry[0 if language == "en" else 1]
    return source.format(*values) if values else source
