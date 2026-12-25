# id, grupo (nó da ElevenLabs), índice, tratamento, falante, inglês, português
L=[
("e_intro","E0",0,"dry","ELIAS","Ruth, it's Elias. I'm at the north trailhead. The truck's dead. I'm going in on foot.","Ruth, é o Elias. Estou na entrada norte da trilha. A caminhonete morreu. Vou seguir a pé."),
("r_intro","R0",0,"radio","RUTH","Copy, Elias. Voss and his crew shot six reels before they vanished. Find the film. And Elias... don't trust the trees.","Entendido, Elias. Voss e a equipe filmaram seis rolos antes de sumir. Ache o filme. E, Elias... não confie nas árvores."),
]
def g(grp,tr,sp,items):
    for i,(k,en,pt) in enumerate(items): L.append((k,grp,i,tr,sp,en,pt))
g("E1","dry","ELIAS",[
("e_camp","This is it. This is where they parked.","É aqui. Foi aqui que eles estacionaram."),
("e_reel1","That's Anna's handwriting on the can.","Essa letra na lata é da Anna."),
("e_seen","Somebody was just standing there. I swear to God, somebody was standing there.","Tinha alguém parado ali. Juro por Deus, tinha alguém parado ali."),
("e_tree","It's just a tree. It's just... a tree.","É só uma árvore. É só... uma árvore."),
("e_corpse","Oh God. Oh my God.","Ai, Deus. Meu Deus."),
("e_animal","Something ate this. No... something took it apart.","Alguma coisa comeu isto. Não... alguma coisa desmontou isto."),
("e_dontrun","Don't run. Don't run. Don't run.","Não corre. Não corre. Não corre."),
("e_anna","Anna? Anna, is that you?","Anna? Anna, é você?"),
("e_before","That wasn't there before.","Isso não estava ali antes.")])
g("E2","dry","ELIAS",[
("e_half","Three reels. Halfway there.","Três rolos. Metade do caminho."),
("e_six","That's all six. Now the radio. I need to get to the radio.","São os seis. Agora o rádio. Preciso chegar ao rádio."),
("e_fuse","The fuse is gone. Somebody pulled it.","O fusível sumiu. Alguém arrancou."),
("e_comeon","Come on, come on... work, damn you.","Vamos, vamos... funciona, desgraça."),
("e_mayday","Mayday, mayday. This is Elias Ward, Blackpine Reserve. I need somebody out here, now.","Mayday, mayday. Aqui é Elias Ward, Reserva Blackpine. Preciso de alguém aqui, agora."),
("e_steps","The footsteps stop when I stop.","Os passos param quando eu paro."),
("e_light","My light. No, no, no, not now.","Minha lanterna. Não, não, não, agora não."),
("e_road","The road. I can see the road.","A estrada. Estou vendo a estrada."),
("e_breath","Every tree out here looks like it's holding its breath.","Cada árvore aqui parece estar prendendo a respiração."),
("e_stump","I've walked past that stump twice.","Já passei por aquele toco duas vezes."),
("e_batt","That battery will do.","Essa bateria serve.")])
g("E3","dry","ELIAS",[
("c_no","No! No, get off me! Get off me! Please!","Não! Não, me solta! Me solta! Por favor!"),
("c_arm","My arm! Oh God, my arm!","Meu braço! Ai, Deus, meu braço!"),
("c_please","Please... please, no more...","Por favor... por favor, chega..."),
("c_sorry","Anna... I'm sorry...","Anna... me perdoa...")])
g("R1","radio","RUTH",[
("r_camp","Elias, the old crew camp should be west of you. Look for the lantern.","Elias, o antigo acampamento deve estar a oeste de você. Procure o lampião."),
("r_alone","You're breathing hard, Elias. Are you alone out there?","Você está ofegante, Elias. Está sozinho aí?"),
("r_tom","Tom Hale's sister still writes to us every October. Nobody answers her anymore.","A irmã do Tom Hale ainda nos escreve todo outubro. Ninguém mais responde."),
("r_still","If you see someone standing still, don't keep your light on them for long. The old rangers used to say that.","Se vir alguém parado, não deixe a luz nele por muito tempo. Os guardas antigos diziam isso."),
("r_fog","Weather's closing in. Fog by midnight.","O tempo está fechando. Neblina até a meia-noite."),
("r_real","Elias? Elias, it's Ruth. I've been calling you for two hours. Why aren't you answering?","Elias? Elias, é a Ruth. Estou te chamando há duas horas. Por que você não responde?"),
("r_who","Elias, I haven't spoken to you since the trailhead. Who have you been talking to?","Elias, eu não falo com você desde a entrada da trilha. Com quem você andou falando?"),
("r_tower","The tower on the south ridge still has power. Find the fuse and three battery cells, then call me on channel nine.","A torre na crista sul ainda tem energia. Ache o fusível e três baterias, e me chame no canal nove."),
("r_coming","I hear you, Elias! They're coming to the fire road. South gate. Just stay alive until they get there!","Estou te ouvindo, Elias! Eles estão indo para a estrada de serviço. Portão sul. Fique vivo até eles chegarem!")])
g("M1","mimic","RUTH?",[
("m_light","Elias. Turn off your light.","Elias. Apague a sua luz."),
("m_breath","You're breathing hard, Elias.","Você está ofegante, Elias."),
("m_closer","Come closer to the trees.","Chegue mais perto das árvores."),
("m_see","I can see you from here.","Eu vejo você daqui.")])
g("V1","tape","VOSS",[
("v1","Scene one, take four. October ninth. The light through these pines is perfect. Tom says he can hear a second set of footsteps on the track. I told him to leave it in.","Cena um, tomada quatro. Nove de outubro. A luz entre esses pinheiros é perfeita. O Tom diz que ouve um segundo par de passos na gravação. Mandei deixar."),
("v2","Reel two. We counted the trees behind the camp for a matte shot. Forty one. The film shows forty two.","Rolo dois. Contamos as árvores atrás do acampamento para um plano. Quarenta e uma. O filme mostra quarenta e duas."),
("v3","Reel three. I understand now. It doesn't hide behind the trees. It stands among them, and it waits for us to stop looking.","Rolo três. Agora eu entendo. Ele não se esconde atrás das árvores. Fica entre elas, e espera a gente parar de olhar."),
("v4","Reel four. It took Tom. It wasn't hungry. It was curious. It opened him the way a child opens a watch.","Rolo quatro. Levou o Tom. Não estava com fome. Estava curioso. Abriu o Tom como uma criança abre um relógio."),
("v5","Reel five. It has learned our voices. Anna is still calling from the creek. Anna has been dead for two days.","Rolo cinco. Aprendeu as nossas vozes. A Anna ainda chama lá do riacho. A Anna está morta há dois dias."),
("v6","Reel six. If you're watching this, it let you find it. It likes an audience. It always lets one of us finish the picture.","Rolo seis. Se você está vendo isto, ele deixou você achar. Ele gosta de plateia. Sempre deixa um de nós terminar o filme.")])
g("T1","tape","TOM",[
("t1","Sound test, Blackpine, nine p.m. No crickets. Twelve years doing this, I've never recorded a forest with no crickets.","Teste de som, Blackpine, nove da noite. Nenhum grilo. Doze anos nisso, e nunca gravei uma floresta sem grilos."),
("t2","Tape two. Played it back at half speed. Under the wind, there's breathing. It's right next to the microphone.","Fita dois. Toquei na metade da velocidade. Por baixo do vento tem uma respiração. Bem ao lado do microfone."),
("t3","Found a deer by the creek. No bites. No blood trail. Its legs were folded, neatly, like laundry.","Achei um cervo perto do riacho. Sem mordidas. Sem rastro de sangue. As pernas dobradas, com cuidado, como roupa passada."),
("t4","It knocks. Three knocks, wood on wood. If you answer, it knocks closer.","Ele bate. Três batidas, madeira em madeira. Se você responde, ele bate mais perto."),
("t5","Voss won't leave. Says we finally have a monster. Nobody told the monster it was a movie.","O Voss não quer ir embora. Diz que enfim temos um monstro. Ninguém avisou ao monstro que era um filme."),
("t6","Found grave markers past the ridge. Every name is from a different year. Every one says October.","Achei lápides depois da crista. Cada nome é de um ano diferente. Todas dizem outubro."),
("t7","I measured the handprint. Nineteen inches, from palm to fingertip.","Medi a marca da mão. Quarenta e oito centímetros, da palma à ponta do dedo."),
("t8","It's outside the tent. It's been using Anna's voice to count to ten. It never gets past nine.","Está do lado de fora da barraca. Está usando a voz da Anna para contar até dez. Nunca passa do nove.")])
g("A1","far","ANNA",[
("a_call","Elias! Elias, over here!","Elias! Elias, aqui!"),
("a_count","One. Two. Three. Four. Five. Six. Seven. Eight. Nine.","Um. Dois. Três. Quatro. Cinco. Seis. Sete. Oito. Nove."),
("a_help","Please help me. Please, somebody.","Por favor, me ajuda. Por favor, alguém."),
("a_turn","Eli. Don't turn around.","Eli. Não se vire."),
("a_last","Eli, if they send you, don't come. I know you'll come anyway. So listen. The gate on the south road... it won't cross the gate. Whatever you hear behind you, even if it's me, don't look back.","Eli, se mandarem você, não venha. Sei que você vem mesmo assim. Então escute. O portão da estrada sul... ele não atravessa o portão. Não importa o que ouvir atrás de você, mesmo que seja eu, não olhe para trás.")])
