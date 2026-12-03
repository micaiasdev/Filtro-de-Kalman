# Roteiro de gravação: rastreamento da bola de ping-pong e detecção de ponto

Trabalho Final de Visão Computacional, 2026.2, **Opção 01** (objeto colorido com oclusões e predição de trajetória), com a detecção de ponto como extensão.

## 1. O que a especificação exige dos vídeos

| Requisito do PDF | Como a gravação atende |
|---|---|
| Vídeos gravados pela própria dupla (webcam/celular) | Todos os clipes abaixo são gravados por vocês. |
| Objeto de cor viva, fundo razoavelmente uniforme | Bola **laranja**, mesa azul ou verde, fundo escuro e liso. |
| Rodar a ≥ 15 fps em 640×480 | Gravar em alta taxa e reduzir para 640×480 no código. |
| Objeto movido, rolando ou lançado | V01 (movido), V03 (rolando), V02 e V04 (lançado). |
| Gravidade como aceleração constante em y | Vista lateral da mesa, com quiques e lançamentos (V02). |
| Experimento (i): trajetória bruta × filtrada | V03 e V02. |
| Experimento (ii): três valores de Σd | V03 (incluindo a mudança brusca de V03b). |
| Experimento (iii): oclusão proposital de **10 a 30 quadros** | V05. |
| Falhas de detecção (oclusão, saída do quadro, iluminação) | V05 e V06. |
| Região de busca descartando medições espúrias | V06c (objeto laranja distrator). |
| Referência marcada à mão em alguns quadros | Planilha de anotação (seção 5). |
| README deve permitir rodar a partir de vídeo gravado | Os arquivos originais acompanham o código. |
| Vídeo de demonstração de 1 a 3 min com oclusão | V07 processado pelo sistema. |

## 2. Material

- **Bola laranja** (a branca se confunde com paredes, reflexos e linhas brancas da mesa no HSV). Tenham 3 bolas iguais.
- Mesa de ping-pong (de preferência azul ou verde) e 2 raquetes.
- Celular com câmera de 60 fps (ou mais) e **tripé**/apoio firme.
- **Anteparo opaco** para a oclusão: papelão, pasta ou livro grande (~30×40 cm), de cor **não laranja** e fosco, com algo para mantê-lo em pé (caixa, livros).
- **Rampa** para rolar a bola: régua com sulco, pedaço de calha ou dois lápis paralelos apoiados em 1 a 3 livros.
- **Fio fino escuro** (linha de costura) e fita adesiva para pendurar a bola, e um cabo de vassoura ou vara para segurar o fio.
- Um suporte escuro pequeno (tampinha preta) para apoiar a bola parada.
- Fita métrica ou régua de 1 m para marcar alturas de soltura.
- Um **objeto laranja extra** para o teste de distrator (tampa, fruta ou a terceira bola).
- Fundo: parede ou pano **escuro e liso** (preto, azul-marinho, verde) atrás da mesa.
- Fita adesiva colorida (não laranja) para marcar no chão a posição do tripé e do anteparo.

## 3. Configuração da câmera e da cena

### Posição

- **Vista lateral**: câmera perpendicular ao comprimento da mesa, alinhada com a **rede**, que fica no centro horizontal do quadro.
- Altura um pouco acima do tampo (~20–40 cm acima da mesa), levemente inclinada para baixo. Assim os quiques aparecem como mudança de sentido em y e a superfície da mesa vira uma linha horizontal na imagem.
- Enquadrar **a mesa inteira mais ~1 m de margem** de cada lado e acima, com o **chão visível** abaixo da mesa. Os jogadores podem aparecer só parcialmente.
- Celular na **horizontal (paisagem)**.
- A câmera **não pode se mexer durante um clipe**. Mantenham a **mesma posição em todos os clipes (V01 a V07)**: assim a rede, o tampo, o HSV e a escala pixel→metro são calibrados uma vez só. Se o tripé mudar de lugar, gravem um V01 novo naquela posição.

### Configurações do celular

- **60 fps** no mínimo; 120 fps se o celular permitir sem cortar demais a resolução. A bola de ping-pong é rápida (5–15 m/s): a 30 fps ela anda até ~0,5 m entre quadros e borra.
- Resolução **720p ou 1080p** (o código reduz para 640×480; manter a proporção ou recortar).
- **Travar foco e exposição** (AE/AF lock: tocar e segurar na mesa). Sem isso o celular muda o brilho quando um jogador entra no quadro e as cores HSV variam.
- **Desligar**: estabilização de vídeo, HDR, zoom digital, filtros/beleza, modo câmera lenta com edição automática.

### Iluminação

- O máximo de luz possível e **uniforme** (luz do teto + luminárias). Mais luz significa tempo de exposição menor e menos borrão de movimento.
- Evitar luz solar direta ou janela no fundo (contraluz e sombras duras).
- Se aparecerem faixas piscando no vídeo (efeito de algumas lâmpadas LED a 60/120 fps), troquem a taxa de quadros ou a fonte de luz.

### Cena

- Retirar do quadro objetos laranja, amarelos ou vermelhos.
- Jogadores com **roupa escura, de manga longa se possível**: a pele tem matiz próximo ao laranja no HSV.

## 4. Os clipes em detalhe

### Regras que valem para todos os clipes

- **Esquerda e direita** são sempre como aparecem na imagem.
- O movimento da bola deve ficar **no plano paralelo à câmera**: ao longo do comprimento da mesa, pela linha central. Movimento em direção à câmera ou para longe dela não é medido pela imagem 2D e muda o tamanho da bola.
- Cada clipe começa com **3 s de cena vazia** e termina com **2 s de cena vazia**.
- Ninguém fica entre a câmera e a mesa, a não ser quando a oclusão faz parte do clipe.
- Nome dos arquivos: `V03a_rolando_media_take2_60fps.mp4`.
- Durante a gravação, uma pessoa da dupla joga ou manipula a bola e a outra cuida da câmera e da planilha de anotação.

---

### V01: Calibração

**Para que serve:** ajustar os limiares HSV e as operações morfológicas; medir Σm (o ruído do detector com a bola parada); medir o diâmetro da bola em pixels (40 mm), que dá a escala pixel→metro.

**Preparação:** prender a bola com um pedacinho de fita na ponta do fio escuro; o fio fica preso na vara, que é segurada firme ou apoiada em algo fixo. Deixar a tampinha preta à mão.

**Roteiro:**
1. 3 s de cena vazia.
2. **Bola parada sobre o tampo**, 5 s em cada posição, sem mão no quadro:
   - extremidade esquerda, em cima da linha branca da borda;
   - meio da metade esquerda;
   - junto à rede, lado esquerdo;
   - junto à rede, lado direito;
   - meio da metade direita;
   - extremidade direita, em cima da linha branca da borda.
3. **Bola pendurada no fio**, 5 s em cada posição, esperando ela parar de balançar antes de contar:
   - ~30 cm acima da rede;
   - ~50 cm acima do meio de cada metade;
   - fora da mesa, à esquerda e à direita, na altura do tampo;
   - abaixo da mesa, perto do chão.
4. **Bola movida devagar** pela ponta dos dedos (uns 2 s para atravessar o quadro), passando pelos quatro cantos do quadro, perto do chão e na frente do corpo e das mãos de quem segura.
5. 2 s de cena vazia.

**Duração e takes:** 60–90 s; 2 takes.

**Conferir depois:** a bola aparece nítida em todas as posições? Nenhum trecho de pele, raquete ou fundo tem a mesma cor?

---

### V02: Quiques e lançamentos

**Para que serve:** validar o modelo de aceleração constante (gravidade em y) contra o de velocidade constante; estimar g em pixels/quadro² e converter para m/s²; testar o detector de quique; medir a predição a k quadros (onde a bola vai tocar o tampo).

#### V02a: Quedas verticais

**Preparação:** prender a fita métrica em pé, fora da linha de visão da bola, ou marcar as alturas de 40 cm e 70 cm numa vara.

**Roteiro:**
1. 3 s de cena vazia.
2. Segurar a bola pela ponta dos dedos na marca de **40 cm** acima do tampo e **abrir os dedos sem empurrar nem girar a bola**.
3. Deixar quicar até quase parar (5 a 8 quiques). Pegar a bola e tirar a mão do quadro. Esperar 2 s.
4. Repetir em 3 posições por metade: perto da rede, no meio e perto da extremidade. São 6 quedas.
5. Repetir 2 quedas de **70 cm** (uma em cada metade).
6. 2 s de cena vazia.

**Duração e takes:** ~60–90 s; 2 takes.

**Anotar:** o número de quiques visíveis em cada queda. É a referência para o detector de quique.

#### V02b: Lançamentos parabólicos

**Roteiro:**
1. 3 s de cena vazia.
2. De pé na extremidade esquerda, lançar a bola por baixo, com a mão, de forma que ela suba, passe por cima da rede e caia na metade direita.
3. Deixar quicar 1 ou 2 vezes e pegar a bola com a mão do lado direito.
4. Lançar de volta da direita para a esquerda.
5. Alternar **arcos baixos** (~30 cm acima da rede) e **arcos altos** (~80 cm acima da rede), sem a bola sair pelo topo do quadro.
6. 10 lançamentos por take. 2 s de cena vazia no final.

**Duração e takes:** ~60 s; 2 takes.

**Cuidados:** a bola deve seguir pela linha central da mesa; não lançar em diagonal nem em direção à câmera.

---

### V03: Bola rolando

**Para que serve:** experimento (i), trajetória bruta × filtrada; experimento (ii), os três valores de Σd (filtro "teimoso", intermediário e "nervoso"); medir o atraso do filtro. Como a bola rola sobre o tampo, o y real é constante, e toda variação de y na medição é ruído, o que facilita medir a variância.

**Preparação:**
- Se der para **retirar a rede**, retirem só para este clipe e para o V05a (a câmera não sai do lugar). Se não der, rolem dentro de uma metade.
- Montar a rampa numa extremidade, apontando pela linha central da mesa. A altura define a velocidade: 1 livro (lenta), 2 livros (média), 3 livros (rápida). Marcar a posição da rampa com fita.

#### V03a: Velocidade constante

**Roteiro:**
1. 3 s de cena vazia.
2. Colocar a bola no topo da rampa e **soltar sem empurrar**. A mão sai do quadro.
3. A bola rola até a outra extremidade; a outra pessoa pega a bola **só no final**, antes de cair.
4. 5 passagens por velocidade.
5. Mudar a rampa para a outra extremidade e repetir no sentido contrário.
6. 2 s de cena vazia.

**Duração e takes:** um take por velocidade (lenta, média, rápida), ~40 s cada, nos dois sentidos. São 30 passagens no total.

#### V03b: Mudança brusca de direção

**Roteiro:**
1. 3 s de cena vazia.
2. Rolar a bola com a mão ao longo da mesa, sem rampa.
3. No meio do percurso, **parar a bola de repente com a ponta do dedo** e rolar de volta no sentido contrário.
4. 5 vezes, variando a força.
5. 2 s de cena vazia.

**Duração e takes:** ~30 s; 2 takes.

**Uso:** mostra o atraso do filtro em manobras bruscas e como ele muda com Σd.

---

### V04: Pontos

**Para que serve:** aplicação principal, detectar quando o ponto foi marcado e para quem; medir acertos, falsos positivos e pontos perdidos; predição a k quadros (onde a bola vai cruzar a rede ou quicar).

**Preparação:**
- Um jogador em cada extremidade (esquerda e direita da imagem), de pé **atrás da mesa no sentido do comprimento**, nunca entre a câmera e a mesa.
- Jogar pela linha central, com a bola indo e voltando no plano paralelo à câmera. Sem diagonais.
- Rede no lugar.

**Tipos de ponto a encenar:**

| Tipo | O que acontece | Ponto para |
|---|---|---|
| **A: Dois quiques** | O jogador deixa a bola passar sem rebater; ela quica duas vezes na metade dele. | Adversário de quem deixou quicar |
| **B: Bola fora** | O jogador rebate forte ou alto; a bola passa por cima da metade adversária **sem quicar** e cai no chão atrás da mesa, dentro do quadro. | Quem não bateu por último |
| **C: Rede** | A bola bate na rede e cai de volta na metade de quem bateu. | Adversário de quem bateu |
| **D: Não devolveu** | A bola quica uma vez na metade do adversário, ele erra a rebatida e a bola cai no chão sem tocar a mesa de novo. | Quem bateu por último |
| **E: Troca sem ponto** | 4 ou mais rebatidas corretas e depois um jogador **pega a bola com a mão**. Não é ponto. | Ninguém (serve para medir falsos positivos) |

**Roteiro de cada take:**
1. 3 s de cena vazia.
2. Começar com **bate-bola leve** (rebatidas lentas e altas) e só depois jogadas mais rápidas.
3. Misturar os tipos A a E ao longo do take, sem uma ordem fixa.
4. Logo depois de cada ponto, a pessoa da câmera fala em voz alta o lado e o tipo: **"ponto direita, A"**. Na troca sem ponto: **"sem ponto"**.
5. **Pausa de 2–3 s** com a bola fora da mesa (na mão, abaixo do tampo) antes da próxima jogada.
6. 2 s de cena vazia no final.

**Duração e takes:** 1–2 min por take, com 8 a 15 jogadas cada. Somando os takes: **pelo menos 5 pontos de cada tipo A–D** e **pelo menos 10 trocas E**. Gravar pelo menos um take só com bate-bola lento e um com ritmo mais rápido.

---

### V05: Oclusão proposital

**Para que serve:** experimento (iii), com **10 a 30 quadros sem medição**; medir quantos quadros o filtro recupera, o erro da estimativa quando a bola reaparece e o crescimento da região de busca.

**Preparação:**
- Colocar o anteparo **em pé entre a câmera e a mesa**, encostado na borda da mesa do lado da câmera, preso com livros ou uma caixa. Ele deve cobrir uma **faixa vertical** da imagem, alta o suficiente para esconder a trajetória da bola nesse trecho, e deixar o resto da mesa visível (incluindo a rede).
- Marcar a posição do anteparo no chão com fita.
- Quantos quadros a bola fica oculta: **largura do anteparo ÷ velocidade da bola × fps**. A 60 fps, 10 a 30 quadros correspondem a 0,17 s a 0,5 s:

| Velocidade da bola | Anteparo 30 cm | Anteparo 40 cm |
|---|---|---|
| 0,6 m/s (rolando devagar) | 30 quadros | 40 quadros |
| 1 m/s | 18 quadros | 24 quadros |
| 2 m/s | 9 quadros | 12 quadros |

#### V05a: Bola rolando atrás do anteparo (oclusão controlada)

**Roteiro:**
1. Mesma rampa do V03, com rede retirada se possível. Anteparo cobrindo o **meio do percurso**.
2. 3 s de cena vazia.
3. 5 passagens em cada velocidade (lenta, média, rápida), nos dois sentidos, como no V03a.
4. 2 s de cena vazia.

**Duração e takes:** um take por velocidade, ~40 s cada. Este é o clipe principal do experimento (iii), porque o modelo de velocidade constante vale de fato atrás do anteparo.

#### V05b: Bola em voo atrás do anteparo

**Roteiro:**
1. Rede no lugar. Anteparo cobrindo o trecho **entre a rede e o ponto onde a bola costuma quicar** numa das metades, para que a bola esteja **em voo** enquanto está escondida.
2. 3 s de cena vazia.
3. 10 lançamentos parabólicos como no V02b, ou trocas de bate-bola lento, passando atrás do anteparo.
4. Variante: mover o anteparo para **cobrir o ponto de quique**. A bola quica escondida, e o filtro tende a errar a saída. Isso mostra a limitação do modelo e é útil para a discussão.
5. 2 s de cena vazia.

**Duração e takes:** ~60 s por take; 1 take com o anteparo no voo e 1 com o anteparo cobrindo o quique.

#### V05c: Mão cobrindo a bola

**Roteiro:**
1. Sem anteparo. 3 s de cena vazia.
2. Mover a bola devagar pela ponta dos dedos ao longo da mesa. No meio do caminho, **fechar a mão sobre a bola por cerca de meio segundo** sem parar o movimento, abrir e continuar.
3. Rolar a bola pela mesa e **passar a outra mão na frente dela**, entre a bola e a câmera.
4. 5 vezes cada. 2 s de cena vazia.

**Duração e takes:** ~40 s; 2 takes.

**Importante:** gravem também algumas passagens **mais longas que 30 quadros** (rolando bem devagar, ou anteparo mais largo), para mostrar até onde o filtro aguenta antes de perder a trilha.

---

### V06: Condições adversas

**Para que serve:** testar as falhas de detecção previstas na especificação (mudança de iluminação, saída do quadro) e a rejeição de medições espúrias pela região de busca derivada da covariância.

#### V06a: Mudança de iluminação

**Roteiro:**
1. 3 s de cena vazia.
2. Bate-bola lento ou bola rolando pela rampa.
3. Durante a jogada, uma pessoa **apaga uma das luzes por ~2 s e acende de novo**. Repetir 3 vezes, com a bola em posições diferentes.
4. 2 s de cena vazia.

A exposição continua travada, então a imagem escurece de verdade e o detector deve falhar nesses trechos.

**Duração e takes:** ~40 s; 2 takes.

#### V06b: Saída do quadro

**Roteiro:**
1. 3 s de cena vazia.
2. Lançar a bola **alto**, de forma que ela saia pelo topo do quadro e volte a cair sobre a mesa. 5 vezes.
3. Rolar a bola para fora pela lateral do quadro; a outra pessoa devolve rolando para dentro. 5 vezes.
4. 2 s de cena vazia.

**Duração e takes:** ~40 s; 2 takes.

#### V06c: Objeto laranja distrator

**Roteiro:**
1. Colocar o **objeto laranja extra parado** sobre a mesa ou ao lado dela, longe da trajetória da bola.
2. 3 s de cena vazia (com o distrator já no lugar).
3. Bate-bola lento ou bola rolando pela rampa por ~20 s.
4. Na segunda metade do take, uma pessoa **move o distrator devagar** pelo fundo ou ao lado da mesa enquanto a bola está em jogo, sem cruzar o caminho dela.
5. 2 s de cena vazia.

**Duração e takes:** ~40 s; 2 takes.

**Uso:** mostra que o detector sozinho escolheria o objeto errado e que a região de busca do filtro descarta essa medição.

---

### V07: Demonstração

**Para que serve:** material bruto para o vídeo de entrega de 1 a 3 minutos, que vai mostrar as sobreposições de medição, predição e estimativa e precisa incluir obrigatoriamente um trecho com oclusão.

**Roteiro:**
1. 3 s de cena vazia, com o anteparo do V05b no lugar.
2. ~20 s de bate-bola lento, com a bola passando atrás do anteparo várias vezes.
3. Uma sequência de pontos de tipos diferentes (A, B, C e D), com as pausas de 2–3 s.
4. Uma passagem com a mão cobrindo a bola.
5. 2 s de cena vazia.

**Duração e takes:** 2–3 min; 2 takes. Escolham o melhor depois de rodar o sistema.

## 5. Anotação (referência manual)

Durante ou logo após cada gravação, preencher uma planilha `anotacoes.csv`:

```
video,tempo_mm:ss,evento,lado,tipo,observacao
V04_pontos_take1_60fps.mp4,00:07,ponto,direita,A,dois quiques na esquerda
V04_pontos_take1_60fps.mp4,00:15,ponto,esquerda,B,bola longa
V04_pontos_take1_60fps.mp4,00:24,sem_ponto,,E,6 rebatidas
V02a_quedas_take1_60fps.mp4,00:05,queda,esquerda,,7 quiques
V05a_rolando_lenta_take1_60fps.mp4,00:04,oclusao,,,passagem 1
```

- O áudio ("ponto direita, A") ajuda a conferir o tempo exato depois.
- No computador, marcar à mão a posição da bola em **alguns quadros** (ex.: 1 a cada 10 quadros, e dentro e logo após cada oclusão). Isso dá o erro médio exigido nos experimentos. Usem o número do quadro, não o tempo.
- Anotar as **medidas reais da mesa** (oficial: 2,74 m × 1,525 m, rede com 15,25 cm) e a distância da câmera à mesa. Com elas dá para converter pixels em metros e comparar a gravidade estimada com 9,8 m/s².

## 6. Depois de gravar

- **Não enviar por WhatsApp** nem apps que recomprimem: eles reduzem a resolução e a taxa de quadros. Transferir por cabo USB, Google Drive ou OneDrive.
- Guardar os originais numa pasta `videos/originais/` e não editar esses arquivos.
- Conferir a taxa de quadros real de cada vídeo (celulares costumam gravar com taxa **variável**):

```python
import cv2
cap = cv2.VideoCapture("videos/originais/V04_pontos_take1_60fps.mp4")
print(cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT),
      cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
```

  Se a taxa variar, converter para taxa constante antes de usar (ex.: `ffmpeg -i entrada.mp4 -vf fps=60 saida.mp4`).
- Assistir alguns trechos rápidos quadro a quadro: se a bola aparecer como um risco longo e apagado, aumentem a luz ou o fps e regravem.

## 7. Checklist rápido antes de apertar o REC

- [ ] Tripé firme, na marca do chão, rede no centro do quadro
- [ ] Mesa inteira visível, com margem e chão aparecendo
- [ ] Celular na horizontal, 60+ fps, sem estabilização, HDR ou zoom
- [ ] Foco e exposição travados
- [ ] Luz forte e uniforme, nada laranja no fundo (exceto no V06c)
- [ ] Material do clipe à mão (rampa, fio, anteparo, distrator)
- [ ] 3 s de cena vazia no início
- [ ] Planilha de anotação aberta
