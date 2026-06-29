import pygame, sys, math
import numpy as np

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

LARGURA, ALTURA = 800, 500
FPS = 60
TELA = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Alex Kidd 2 - Demo")
RELOGIO = pygame.time.Clock()

BRANCO      = (255,255,255)
PRETO       = (0,0,0)
AZUL_CEU    = (110,180,255)
VERDE       = (60,180,60)
VERDE_ESC   = (30,120,30)
MARROM      = (120,80,30)
AMARELO     = (255,220,0)
AMARELO_ESC = (180,140,0)
VERMELHO    = (220,40,40)
LARANJA     = (255,140,0)
CINZA       = (160,160,160)
ROXO        = (140,60,200)
ROSA        = (255,160,180)

FONTE_GRANDE  = pygame.font.SysFont("Arial", 48, bold=True)
FONTE_MEDIA   = pygame.font.SysFont("Arial", 28, bold=True)
FONTE_PEQUENA = pygame.font.SysFont("Arial", 20)

GRAVIDADE      = 0.55
VELOCIDADE_MOV = 4
FORCA_PULO     = -13

# ═══════════════════════════════════════════════
#  SONS 8-BIT
# ═══════════════════════════════════════════════
def _stereo(onda, vol=0.3):
    a = (onda * vol * 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([a, a]))

def gerar_som_pulo():
    taxa=44100; t=np.linspace(0,0.18,int(taxa*0.18),endpoint=False)
    freq=np.linspace(300,700,len(t))
    return _stereo(np.sign(np.sin(2*np.pi*np.cumsum(freq)/taxa))*np.linspace(1,0,len(t)), 0.25)

def gerar_som_dano():
    taxa=44100; t=np.linspace(0,0.35,int(taxa*0.35),endpoint=False)
    freq=np.linspace(600,80,len(t))
    return _stereo(np.sign(np.sin(2*np.pi*np.cumsum(freq)/taxa))*np.linspace(1,0,len(t)), 0.4)

def gerar_som_moeda():
    taxa=44100; t=np.linspace(0,0.15,int(taxa*0.15),endpoint=False)
    return _stereo((np.sin(2*np.pi*1200*t)+np.sin(2*np.pi*1600*t))*0.5*np.linspace(1,0,len(t)), 0.3)

def gerar_som_vitoria():
    taxa=44100; segs=[]
    for freq in [523,659,784,1047]:
        t=np.linspace(0,0.12,int(taxa*0.12),endpoint=False)
        segs.append((np.sign(np.sin(2*np.pi*freq*t))*np.linspace(1,0.3,len(t))*0.3*32767).astype(np.int16))
    onda=np.concatenate(segs)
    return pygame.sndarray.make_sound(np.column_stack([onda,onda]))

def gerar_som_derrota():
    taxa=44100; segs=[]
    for freq in [392,330,262,196]:
        t=np.linspace(0,0.18,int(taxa*0.18),endpoint=False)
        segs.append((np.sign(np.sin(2*np.pi*freq*t))*np.linspace(1,0,len(t))*0.3*32767).astype(np.int16))
    onda=np.concatenate(segs)
    return pygame.sndarray.make_sound(np.column_stack([onda,onda]))

def gerar_musica_fundo():
    taxa=44100; segs=[]
    for freq in [262,330,392,330,220,262,330,262,175,220,262,220,196,247,294,247]:
        t=np.linspace(0,0.13,int(taxa*0.13),endpoint=False)
        seg=np.sign(np.sin(2*np.pi*freq*t))
        env=np.concatenate([np.linspace(0,1,len(seg)//4), np.linspace(1,0.6,len(seg)-len(seg)//4)])
        segs.append((seg*env*0.12*32767).astype(np.int16))
    onda=np.concatenate(segs)
    return pygame.sndarray.make_sound(np.column_stack([onda,onda]))

class Sons:
    _inst = None
    @classmethod
    def get(cls):
        if cls._inst is None: cls._inst = cls()
        return cls._inst
    def __init__(self):
        pygame.mixer.set_num_channels(8)
        self.pulo    = gerar_som_pulo()
        self.dano    = gerar_som_dano()
        self.moeda   = gerar_som_moeda()
        self.vitoria = gerar_som_vitoria()
        self.derrota = gerar_som_derrota()
        self.musica  = gerar_musica_fundo()
        self._ok     = False
    def tocar_musica(self):
        if not self._ok: self.musica.play(loops=-1); self._ok=True
    def parar_musica(self):
        self.musica.stop(); self._ok=False

# ═══════════════════════════════════════════════
#  ÍCONES HUD
# ═══════════════════════════════════════════════
def desenhar_coracao(tela, x, y, s=20):
    pygame.draw.circle(tela, VERMELHO,     (x+s//4,   y+s//4),   s//4)
    pygame.draw.circle(tela, VERMELHO,     (x+3*s//4, y+s//4),   s//4)
    pygame.draw.polygon(tela, VERMELHO,    [(x,y+s//3),(x+s,y+s//3),(x+s//2,y+s)])
    pygame.draw.circle(tela, (255,120,120),(x+s//4-1, y+s//4-1), s//8)

def desenhar_estrela(tela, x, y, s=20):
    cx,cy=x+s//2,y+s//2; re,ri=s//2,s//5; pts=[]
    for i in range(10):
        ang=math.radians(-90+i*36); r=re if i%2==0 else ri
        pts.append((cx+r*math.cos(ang), cy+r*math.sin(ang)))
    pygame.draw.polygon(tela, AMARELO, pts)
    pygame.draw.polygon(tela, AMARELO_ESC, pts, 1)

# ═══════════════════════════════════════════════
#  MOEDA
# ═══════════════════════════════════════════════
def criar_surface_moeda(raio=10):
    tam=raio*2+4; s=pygame.Surface((tam,tam),pygame.SRCALPHA); cx=cy=tam//2
    pygame.draw.circle(s,(200,160,0),(cx,cy),raio)
    pygame.draw.circle(s,(255,210,30),(cx,cy),raio-2)
    pygame.draw.circle(s,(255,245,130),(cx-raio//3,cy-raio//3),raio//3)
    pygame.draw.circle(s,(140,100,0),(cx,cy),raio,2)
    f=pygame.font.SysFont("Arial",raio,bold=True)
    t=f.render("$",True,(140,90,0)); s.blit(t,(cx-t.get_width()//2,cy-t.get_height()//2))
    return s

class Moeda(pygame.sprite.Sprite):
    IMG = None
    def __init__(self,x,y):
        super().__init__()
        if Moeda.IMG is None: Moeda.IMG = criar_surface_moeda(10)
        self.image=Moeda.IMG; self.rect=self.image.get_rect(center=(x,y))
        self._by=y; self._t=0
    def update(self):
        self._t+=0.07; self.rect.centery=self._by+int(3*math.sin(self._t))

# ═══════════════════════════════════════════════
#  EFEITO DE DANO
# ═══════════════════════════════════════════════
class EfeitoDano:
    def __init__(self):
        self._f=0; self._s=pygame.Surface((LARGURA,ALTURA),pygame.SRCALPHA)
        self._s.fill((220,0,0,110))
    def ativar(self): self._f=20
    def update(self):
        if self._f>0: self._f-=1
    def draw(self,tela):
        if self._f>0:
            self._s.set_alpha(int(110*(self._f/20))); tela.blit(self._s,(0,0))

# ═══════════════════════════════════════════════
#  SPRITES DO ALEX KIDD
# ═══════════════════════════════════════════════
def carregar_sprites():
    try:
        sheet = pygame.image.load("assets/alex_sheet.png").convert_alpha()
        FW, FH = 32, 48

        # Recorta um frame da sheet pelo índice (coluna)
        def frame(idx):
            s = pygame.Surface((FW, FH), pygame.SRCALPHA)
            s.blit(sheet, (0, 0), (idx * FW, 0, FW, FH))
            return s

        def frame_vermelho(surf):
            resultado = surf.copy()
            arr = pygame.surfarray.pixels3d(resultado)
            alpha = pygame.surfarray.pixels_alpha(resultado)
            mascara = alpha > 10
            # Aumenta canal vermelho, reduz verde e azul nos pixels visíveis
            arr[:,:,0] = np.where(mascara, np.minimum(arr[:,:,0].astype(int) + 120, 255), arr[:,:,0])
            arr[:,:,1] = np.where(mascara, arr[:,:,1] // 3, arr[:,:,1])
            arr[:,:,2] = np.where(mascara, arr[:,:,2] // 3, arr[:,:,2])
            del arr, alpha  # libera o lock do surfarray
            return resultado

        sprites = {}
        mapeamento = {
            "par_D":  [0],
            "walk_D": [1, 2, 3],
            "pulo_D": [4],
            "par_E":  [5],
            "walk_E": [6, 7, 8],
            "pulo_E": [9],
        }

        for nome, indices in mapeamento.items():
            frames_normais = [frame(i) for i in indices]
            sprites[nome]         = frames_normais
            sprites[nome+"_dano"] = [frame_vermelho(f) for f in frames_normais]

        return sprites

    except Exception as e:
        print(f"[Sprite] {e} — usando placeholder")
        return None

# ═══════════════════════════════════════════════
#  JOGADOR
# ═══════════════════════════════════════════════
class Jogador(pygame.sprite.Sprite):
    ANIM_TICK = 8

    def __init__(self, x, y):
        super().__init__()
        self._sprites     = carregar_sprites()
        self._usar_sprite = self._sprites is not None
        self._FW, self._FH = 32, 48

        if self._usar_sprite:
            self.image = self._sprites["par_D"][0]
        else:
            self._criar_placeholder()

        self.rect = self.image.get_rect(topleft=(x, y))

        self.vel_y       = 0
        self.no_chao     = False
        self.olhando_dir = True

        self.vidas      = 3
        self.moedas     = 0
        self.invencivel = 0
        self.morto      = False

        self._estado_atual = "par_D"
        self._frame_idx    = 0
        self._frame_tick   = 0

    def _criar_placeholder(self):
        self.image = pygame.Surface((self._FW, self._FH), pygame.SRCALPHA)
        s = self.image; s.fill((0,0,0,0))
        pygame.draw.rect(s,LARANJA,(8,18,20,22))
        pygame.draw.ellipse(s,ROSA,(4,2,28,24))
        pygame.draw.circle(s,PRETO,(22,11),3)
        pygame.draw.ellipse(s,ROSA,(0,8,8,10))
        pygame.draw.ellipse(s,ROSA,(28,8,8,10))
        pygame.draw.rect(s,MARROM,(8,38,8,10))
        pygame.draw.rect(s,MARROM,(20,38,8,10))

    def _calcular_estado(self, movendo):
        if not self.no_chao:
            return "pulo_D" if self.olhando_dir else "pulo_E"
        if movendo:
            return "walk_D" if self.olhando_dir else "walk_E"
        return "par_D" if self.olhando_dir else "par_E"

    def _atualizar_animacao(self, movendo):
        if not self._usar_sprite:
            return

        novo_estado = self._calcular_estado(movendo)

        if novo_estado != self._estado_atual:
            self._estado_atual = novo_estado
            self._frame_idx    = 0
            self._frame_tick   = 0

        frames = self._sprites[self._estado_atual]

        self._frame_tick += 1
        if self._frame_tick >= self.ANIM_TICK:
            self._frame_tick = 0
            self._frame_idx  = (self._frame_idx + 1) % len(frames)

        self.image = frames[self._frame_idx]


    def processar_input(self):
        k = pygame.key.get_pressed()
        movendo = False

        if k[pygame.K_LEFT]:
            self.rect.x -= VELOCIDADE_MOV
            self.olhando_dir = False
            movendo = True
        if k[pygame.K_RIGHT]:
            self.rect.x += VELOCIDADE_MOV
            self.olhando_dir = True
            movendo = True

        if k[pygame.K_SPACE] and self.no_chao:
            self.vel_y   = FORCA_PULO
            self.no_chao = False
            Sons.get().pulo.play()

        return movendo

    def aplicar_gravidade(self):
        if not self.no_chao:
            self.vel_y += GRAVIDADE
        else:
            self.vel_y = 0 
        self.rect.y += int(self.vel_y)

    def colidir_plataformas(self, plats):
        self.no_chao = False
        for p in plats:
            if self.rect.colliderect(p.rect):
                if self.vel_y >= 0:
                    self.rect.bottom = p.rect.top + 1
                    self.vel_y = 0
                    self.no_chao = True
                elif self.vel_y < 0:
                    self.rect.top = p.rect.bottom
                    self.vel_y = 0

    def tomar_dano(self, ef):
        if self.invencivel > 0: return
        self.vidas -= 1; self.invencivel = 90
        direcao = 1 if self.olhando_dir else -1
        self.vel_y = -8; self.rect.x -= direcao * 20
        ef.ativar(); Sons.get().dano.play()
        if self.vidas <= 0: self.morto = True

    def update(self, plats, ef=None):
        if self.morto: return
        movendo = self.processar_input()
        self.aplicar_gravidade()
        self.colidir_plataformas(plats)
        self._atualizar_animacao(movendo)
        self.rect.x = max(0, min(self.rect.x, LARGURA - self._FW))
        if self.rect.top > ALTURA: self.vidas = 0; self.morto = True
        if self.invencivel > 0: self.invencivel -= 1

    def draw(self, tela):
        if self._usar_sprite and self.invencivel > 0 and (self.invencivel // 8) % 2 == 0:
            frames_dano = self._sprites.get(self._estado_atual + "_dano")
            if frames_dano:
                idx = min(self._frame_idx, len(frames_dano) - 1)
                tela.blit(frames_dano[idx], self.rect)
                return
        tela.blit(self.image, self.rect)

# ═══════════════════════════════════════════════
#  PLATAFORMA
# ═══════════════════════════════════════════════
class Plataforma(pygame.sprite.Sprite):
    def __init__(self,x,y,larg,alt=18,cor=VERDE):
        super().__init__()
        self.image=pygame.Surface((larg,alt)); self.image.fill(cor)
        pygame.draw.rect(self.image,VERDE_ESC,(0,0,larg,4))
        pygame.draw.rect(self.image,MARROM,(0,0,larg,alt),2)
        self.rect=self.image.get_rect(topleft=(x,y))

# ═══════════════════════════════════════════════
#  INIMIGO
# ═══════════════════════════════════════════════
class Inimigo(pygame.sprite.Sprite):
    def __init__(self,x,y,le,ld):
        super().__init__()
        self.image=pygame.Surface((32,32),pygame.SRCALPHA); s=self.image; s.fill((0,0,0,0))
        pygame.draw.ellipse(s,VERMELHO,(2,6,28,22)); pygame.draw.ellipse(s,ROXO,(6,0,20,16))
        pygame.draw.circle(s,AMARELO,(11,6),3); pygame.draw.circle(s,AMARELO,(21,6),3)
        pygame.draw.circle(s,PRETO,(11,6),1);   pygame.draw.circle(s,PRETO,(21,6),1)
        pygame.draw.rect(s,ROXO,(8,26,6,6));     pygame.draw.rect(s,ROXO,(18,26,6,6))
        self.rect=self.image.get_rect(topleft=(x,y))
        self.vel=2; self.le=le; self.ld=ld
    def update(self):
        self.rect.x+=self.vel
        if self.rect.right>=self.ld or self.rect.left<=self.le: self.vel*=-1

# ═══════════════════════════════════════════════
#  NÍVEL
# ═══════════════════════════════════════════════
def criar_nivel():
    P=pygame.sprite.Group(); M=pygame.sprite.Group(); I=pygame.sprite.Group()
    for args in [(0,460,300),(350,460,150),(550,460,250),(100,370,120),
                 (300,310,100),(480,360,130),(650,300,100),(200,230,140),(450,200,120)]:
        P.add(Plataforma(*args))
    for x,y in [(150,340),(200,340),(250,340),(340,275),(370,275),(400,275),
                (510,330),(550,330),(590,330),(670,265),(710,265),
                (240,195),(280,195),(320,195),(480,165),(510,165),(540,165)]:
        M.add(Moeda(x,y))
    for args in [(100,432,0,300),(550,432,550,800),(490,332,480,610),(210,202,200,340)]:
        I.add(Inimigo(*args))
    return P,M,I

# ═══════════════════════════════════════════════
#  HUD
# ═══════════════════════════════════════════════
def desenhar_hud(tela, jogador, total):
    for i in range(jogador.vidas): desenhar_coracao(tela, 10+i*26, 12, 20)
    desenhar_estrela(tela, 10, 42, 20)
    t=FONTE_PEQUENA.render(f"{jogador.moedas} / {total}", True, AMARELO)
    tela.blit(t, (34, 44))

# ═══════════════════════════════════════════════
#  TELAS
# ═══════════════════════════════════════════════
def tela_menu():
    Sons.get().tocar_musica()
    while True:
        TELA.fill(AZUL_CEU)
        pygame.draw.rect(TELA,VERDE,(0,440,LARGURA,60))
        pygame.draw.rect(TELA,VERDE_ESC,(0,440,LARGURA,6))
        s=FONTE_GRANDE.render("ALEX KIDD 2",True,MARROM); TELA.blit(s,(LARGURA//2-s.get_width()//2+3,83))
        s=FONTE_GRANDE.render("ALEX KIDD 2",True,AMARELO); TELA.blit(s,(LARGURA//2-s.get_width()//2,80))
        s=FONTE_MEDIA.render("- D E M O -",True,BRANCO); TELA.blit(s,(LARGURA//2-s.get_width()//2,140))
        for i,(txt,cor) in enumerate([("CONTROLES:",AMARELO),("← →    Mover",BRANCO),
                                       ("ESPAÇO    Pular",BRANCO),("ESC      Voltar ao menu",BRANCO)]):
            r=FONTE_PEQUENA.render(txt,True,cor); TELA.blit(r,(LARGURA//2-r.get_width()//2,210+i*28))
        r=FONTE_PEQUENA.render("Colete todas as moedas sem perder as 3 vidas!",True,AMARELO)
        r=FONTE_PEQUENA.render("Desenvolvido por: João Nóbrega",True,BRANCO)
        TELA.blit(r,(LARGURA//2-r.get_width()//2,340))
        r=FONTE_MEDIA.render("[ ENTER ] — JOGAR",True,VERDE)
        TELA.blit(r,(LARGURA//2-r.get_width()//2,390))
        pygame.display.flip()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_RETURN: Sons.get().parar_musica(); return
                if ev.key==pygame.K_ESCAPE: pygame.quit(); sys.exit()

def tela_game_over():
    Sons.get().derrota.play()
    while True:
        TELA.fill(PRETO)
        r=FONTE_GRANDE.render("GAME OVER",True,VERMELHO); TELA.blit(r,(LARGURA//2-r.get_width()//2,160))
        r=FONTE_MEDIA.render("[ ENTER ] Tentar novamente   [ ESC ] Menu",True,BRANCO)
        TELA.blit(r,(LARGURA//2-r.get_width()//2,260)); pygame.display.flip()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_RETURN: return "reiniciar"
                if ev.key==pygame.K_ESCAPE: return "menu"

def tela_vitoria():
    Sons.get().vitoria.play()
    while True:
        TELA.fill((20,20,60))
        r=FONTE_GRANDE.render("VOCÊ VENCEU!",True,AMARELO); TELA.blit(r,(LARGURA//2-r.get_width()//2,160))
        r=FONTE_MEDIA.render("[ ENTER ] Jogar novamente   [ ESC ] Menu",True,BRANCO)
        TELA.blit(r,(LARGURA//2-r.get_width()//2,260)); pygame.display.flip()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_RETURN: return "reiniciar"
                if ev.key==pygame.K_ESCAPE: return "menu"

# ═══════════════════════════════════════════════
#  LOOP DO JOGO
# ═══════════════════════════════════════════════
def loop_jogo():
    plats,moedas,inimigos=criar_nivel()
    total=len(moedas)
    jogador=Jogador(60,412)
    ef=EfeitoDano()
    Sons.get().tocar_musica()

    while True:
        RELOGIO.tick(FPS)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE:
                Sons.get().parar_musica(); return "menu"

        jogador.update(plats,ef); inimigos.update(); moedas.update(); ef.update()

        col=pygame.sprite.spritecollide(jogador,moedas,True)
        if col: jogador.moedas+=len(col); Sons.get().moeda.play()
        if pygame.sprite.spritecollide(jogador,inimigos,False): jogador.tomar_dano(ef)

        if jogador.morto:         Sons.get().parar_musica(); return "game_over"
        if jogador.moedas>=total: Sons.get().parar_musica(); return "vitoria"

        TELA.fill(AZUL_CEU)
        for nx,ny in [(80,60),(280,40),(500,80),(680,50)]:
            pygame.draw.ellipse(TELA,BRANCO,(nx,ny,90,35))
            pygame.draw.ellipse(TELA,BRANCO,(nx+20,ny-15,60,30))
        plats.draw(TELA); moedas.draw(TELA); inimigos.draw(TELA)
        jogador.draw(TELA); ef.draw(TELA)
        desenhar_hud(TELA,jogador,total)
        pygame.display.flip()

# ═══════════════════════════════════════════════
#  PONTO DE ENTRADA
# ═══════════════════════════════════════════════
def main():
    Sons.get(); estado="menu"
    while True:
        if   estado=="menu":      tela_menu(); estado="jogo"
        elif estado=="jogo":      estado=loop_jogo()
        elif estado=="game_over": estado="jogo" if tela_game_over()=="reiniciar" else "menu"
        elif estado=="vitoria":   estado="jogo" if tela_vitoria()=="reiniciar"   else "menu"

if __name__=="__main__":
    main()
