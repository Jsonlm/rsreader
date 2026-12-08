# RS Reader

[🇪🇸 Español](README.md) · [🇬🇧 English](README.en.md) · **🇧🇷 Português (Brasil)**

Aplicativo para Windows que explora cartões SD e imagens de disco `dd`/`img` com particionamento Linux, como os usados em consoles portáteis retrô e Raspberry Pi. A leitura é segura por padrão. A gravação em ext4 é experimental e só está disponível para imagens de disco.

## Comece aqui: guia rápido

1. Conecte o cartão SD. Para abrir um disco físico, execute o RS Reader como administrador.
2. Clique em **Atualizar discos**, escolha a unidade USB pelo nome ou capacidade e clique em **Abrir disco**.
3. Em **Partições**, selecione **EEROMS (FAT32)** e abra a pasta do sistema, por exemplo `gba` ou `psp`.
4. Adicione jogos com **Adicionar arquivos…**, arrastando-os ou colando com `Ctrl+V`. Confirme a gravação; arquivos existentes não são substituídos.
5. Para extrair, selecione os arquivos e clique em **Extrair seleção**. Para excluir um arquivo, clique com o botão direito e confirme.

**Para imagens .img ou .dd:** clique em **Abrir imagem** e escolha uma partição. Faça uma cópia antes de modificá-la. A gravação ext4 é experimental e o instalador atual não inclui a ponte nativa.

**Ao terminar**, ejete o cartão SD pelo Windows. Em cartões físicos, o app só copia ou exclui arquivos individuais da EEROMS; não grava setores brutos nem apaga pastas.

## Contato e ideias

[Relatar um erro ou sugerir uma ideia](https://github.com/Jsonlm/rsreader/issues/new). Não anexe senhas nem imagens de disco com dados pessoais.



## Apoie o projeto

Se o RS Reader for útil para você, apoie o desenvolvimento com uma contribuição voluntária:

[![Apoie com PayPal](assets/paypal-donate-pt-BR.svg)](https://www.paypal.com/donate/?hosted_button_id=F3CQWC6LWBS2L)

Você também pode escanear este código QR para abrir a página de doações do PayPal:

![Código QR de doações do RS Reader](assets/paypal-donate-qr.png)

## Downloads para Windows

[Baixar o instalador do Windows (.exe)](https://github.com/Jsonlm/rsreader/releases) · [Ver versões e ZIPs portáteis](https://github.com/Jsonlm/rsreader/releases)

Consulte [PROJECT_AUDIT.md](PROJECT_AUDIT.md) para ver a análise técnica e o roteiro de melhorias (atualmente em espanhol).

O aplicativo detecta partições e permite navegar e extrair arquivos. Também pode copiar arquivos para a partição física FAT32 `EEROMS` por meio do volume montado pelo Windows, sempre com confirmação explícita. Com a ponte nativa compilada, pode adicionar arquivos a imagens ext2/3/4 compatíveis. Ele não grava setores brutos em discos físicos.

## Como executar

Python 3.14 (ou outra versão recente do Python 3), com `customtkinter` e `ext2py`:

```text
python app.py
```

Se precisar instalar as dependências e o `pip.exe` estiver bloqueado pelo App Control:

```text
python -m pip install -r requirements.txt
```

Testes automatizados:

```text
python -m unittest discover -s tests -v
```

## Recursos

- Abrir imagens de disco `.img`, `.dd`, `.raw`, `.iso` e `.bin`.
- Listar discos físicos do Windows (`PhysicalDriveN`) usando WMI/CIM e abri-los como `\\.\PhysicalDriveN` (**execute o aplicativo como administrador**).
- Detectar a conexão e a remoção de discos USB e atualizar a lista automaticamente. **Atualizar discos** continua disponível como opção manual. O aplicativo não abre nenhuma unidade automaticamente.
- Ler tabelas de partição **MBR** (incluindo partições estendidas / EBR) e **GPT**.
- Detectar ext2/3/4, FAT12/16/32, NTFS, exFAT, swap do Linux, LVM (`LABELONE`), XFS, Btrfs e ISO9660.
- Navegar e **extrair arquivos** de:
  - **ext2/3/4** (usando a biblioteca `ext2py`)
  - **FAT** (como a partição de inicialização típica do Raspberry Pi)
- Adicionar arquivos do Windows a uma **partição ext2/3/4 dentro de uma imagem de disco**. O aplicativo solicita confirmação explícita, bloqueia recursos ext incompatíveis e não substitui arquivos existentes.
- Copiar arquivos para a partição **EEROMS FAT32** de um cartão SD físico usando o driver de volumes do Windows. Se a partição não tiver uma letra de unidade, o aplicativo oferece uma letra disponível após confirmação. A cópia também exige confirmação e não substitui arquivos existentes. Na pasta de destino, você pode arrastar arquivos do Explorador de Arquivos, copiá-los e pressionar `Ctrl+V`, ou clicar em **Adicionar arquivos…**. O menu do botão direito permite excluir arquivos individuais de EEROMS após confirmação.
- Usar as imagens de exemplo em `samples/sample_mbr.img` e `samples/sample_gpt.img`, ou clicar em **Criar amostras**.

## Limitações

- Não formata, redimensiona, repara nem clona discos.
- Não grava setores brutos diretamente em cartões SD ou discos físicos. Em mídias físicas, só copia ou exclui arquivos individuais na partição `EEROMS` FAT32 montada pelo Windows; não exclui pastas.
- A gravação em ext4 é experimental. Faça uma cópia do arquivo `.img`/`.dd` antes; o mecanismo rejeita sistemas de arquivos sujos e recursos ext que não suporta.
- Não navega em NTFS, exFAT, XFS, Btrfs, LVM ou swap; apenas os detecta.
- Atribuir uma letra de unidade a `EEROMS` altera o ponto de montagem do Windows e só é feito após sua confirmação no aplicativo.
- LVM criptografado, RAID, BitLocker e recursos ext não suportados pelo mecanismo de gravação estão fora do escopo.
- A navegação em modo somente leitura não modifica nem reproduz o journal; o importador só aceita partições ext limpas.

## Uso típico: Raspberry Pi

1. Remova o cartão microSD ou abra uma imagem `.img` do Raspberry Pi OS.
2. Você verá uma partição FAT (`boot`, com arquivos como `config.txt` e `kernel*.img`) e uma partição ext4 (a raiz do Linux).
3. Abra a partição desejada e extraia os arquivos para uma pasta do Windows.

Para adicionar jogos a uma imagem compatível, selecione a partição ext, navegue até a pasta de ROMs e clique em **Adicionar arquivos…**. Compile a ponte seguindo o guia [native/README.md](native/README.md). Depois de gravar, confira a imagem no Linux antes de usá-la.

## Licença

O projeto é distribuído sob **GPL-2.0-only** devido à integração do `lwext4`. A licença original e os avisos de `vendor/lwext4` também são mantidos.

Os discos físicos são lidos com I/O alinhado por setor, conforme exigido pelo Windows para `PhysicalDrive`.
