"""Email texts for the supporters radar. Facts come only from story/facts.json.
{name} = organisation name. Keep every text short, honest and with the opt-out line."""

LINKS = "{donate}\n{site}"

T = {
"en": {
 "subject": "Nine people in one torn tent in Gaza: a request to {name}",
 "follow_subject": "Re: Nine people in one torn tent in Gaza: a request to {name}",
 "hello": "Dear {name} team,",
 "story": ("My name is Muatsem Hateem. I am writing from Gaza, where nine of us, my family and our grandmother, "
           "share one torn tent. We have been displaced eight times and our home in Rafah is gone. There is no electricity, "
           "getting water can take around six hours a day, and my sister, who lives with one kidney, needs medication that is hard to find. "
           "We are afraid of the winter."),
 "ask": {
  "mosque": "If you feel it is appropriate, could you share our fundraiser with your community, for example in your newsletter, a WhatsApp group or after Friday prayer?",
  "church": "I know your community cares for people in need. If it feels right to you, could you share our fundraiser with your members or in your newsletter?",
  "business": "If you are willing, could you share our fundraiser with your customers, for example by showing the link at your counter or on your social media?",
  "community": "If it feels right, could you share our fundraiser with your members or in your group chats?"},
 "links": "Our fundraiser: {donate}\nOur story and photos: {site}",
 "thanks": "Thank you for reading.",
 "optout": "If you would rather not hear from me, just reply \"no\" and I will not write again.",
 "sign": "Muatsem Hateem\n(Donations are collected with the help of DelgadoSilva in Spain.)",
 "follow": ("Dear {name} team,\n\nI wrote to you last week about my family in Gaza: nine people in one torn tent, in the cold. "
            "I am writing only once more in case my first message got lost. This is my last message.\n\n"
            "Our fundraiser: {donate}\nOur story: {site}\n\nThank you,\nMuatsem Hateem"),
},
"de": {
 "subject": "Neun Menschen in einem zerrissenen Zelt in Gaza: eine Bitte an {name}",
 "follow_subject": "Re: Neun Menschen in einem zerrissenen Zelt in Gaza: eine Bitte an {name}",
 "hello": "Liebes Team von {name},",
 "story": ("mein Name ist Muatsem Hateem. Ich schreibe Ihnen aus Gaza. Wir sind neun Menschen, meine Familie und unsere Großmutter, "
           "und wir leben zusammen in einem einzigen zerrissenen Zelt. Wir wurden achtmal vertrieben, unser Haus in Rafah gibt es nicht mehr. "
           "Wir haben keinen Strom, Wasser zu holen dauert oft rund sechs Stunden am Tag, und meine Schwester lebt mit nur einer Niere "
           "und braucht Medikamente, die kaum zu bekommen sind. Wir haben Angst vor dem Winter."),
 "ask": {
  "mosque": "Wenn Sie es für passend halten: Könnten Sie unsere Spendenaktion mit Ihrer Gemeinde teilen, zum Beispiel im Newsletter, in einer WhatsApp-Gruppe oder nach dem Freitagsgebet?",
  "church": "Ich weiß, dass Ihre Gemeinde sich für Menschen in Not einsetzt. Wenn es für Sie stimmig ist: Könnten Sie unsere Spendenaktion mit Ihren Mitgliedern oder im Gemeindebrief teilen?",
  "business": "Wenn Sie dazu bereit sind: Könnten Sie unsere Spendenaktion mit Ihren Gästen teilen, zum Beispiel mit dem Link an der Kasse oder in Ihren sozialen Medien?",
  "community": "Wenn es für Sie passt: Könnten Sie unsere Spendenaktion mit Ihren Mitgliedern oder in Ihren Gruppen teilen?"},
 "links": "Unsere Spendenaktion: {donate}\nUnsere Geschichte und Fotos: {site}",
 "thanks": "Danke, dass Sie das gelesen haben.",
 "optout": "Wenn Sie keine Nachricht mehr von mir möchten, antworten Sie einfach mit \"nein\". Dann schreibe ich nicht wieder.",
 "sign": "Muatsem Hateem\n(Die Spenden werden mit Hilfe von DelgadoSilva in Spanien gesammelt.)",
 "follow": ("Liebes Team von {name},\n\nich habe Ihnen letzte Woche über meine Familie in Gaza geschrieben: neun Menschen in einem zerrissenen Zelt, in der Kälte. "
            "Ich schreibe nur noch dieses eine Mal, falls meine erste Nachricht untergegangen ist. Danach schreibe ich nicht wieder.\n\n"
            "Unsere Spendenaktion: {donate}\nUnsere Geschichte: {site}\n\nDanke,\nMuatsem Hateem"),
},
"fr": {
 "subject": "Neuf personnes sous une tente déchirée à Gaza : une demande à {name}",
 "follow_subject": "Re: Neuf personnes sous une tente déchirée à Gaza : une demande à {name}",
 "hello": "Chère équipe de {name},",
 "story": ("je m'appelle Muatsem Hateem et je vous écris de Gaza. Nous sommes neuf, ma famille et notre grand-mère, "
           "à vivre sous une seule tente déchirée. Nous avons été déplacés huit fois et notre maison à Rafah n'existe plus. "
           "Nous n'avons pas d'électricité, aller chercher de l'eau peut prendre environ six heures par jour, et ma sœur, qui vit avec un seul rein, "
           "a besoin de médicaments très difficiles à trouver. Nous avons peur de l'hiver."),
 "ask": {
  "mosque": "Si cela vous semble approprié, pourriez-vous partager notre collecte avec votre communauté, par exemple dans votre lettre d'information, un groupe WhatsApp ou après la prière du vendredi ?",
  "church": "Je sais que votre communauté se soucie des personnes dans le besoin. Si cela vous semble juste, pourriez-vous partager notre collecte avec vos membres ou dans votre bulletin ?",
  "business": "Si vous le voulez bien, pourriez-vous partager notre collecte avec vos clients, par exemple en affichant le lien à votre comptoir ou sur vos réseaux sociaux ?",
  "community": "Si cela vous convient, pourriez-vous partager notre collecte avec vos membres ou dans vos groupes ?"},
 "links": "Notre collecte : {donate}\nNotre histoire et nos photos : {site}",
 "thanks": "Merci de m'avoir lu.",
 "optout": "Si vous préférez ne plus recevoir de message de ma part, répondez simplement \"non\" et je ne vous écrirai plus.",
 "sign": "Muatsem Hateem\n(Les dons sont collectés avec l'aide de DelgadoSilva, en Espagne.)",
 "follow": ("Chère équipe de {name},\n\nje vous ai écrit la semaine dernière au sujet de ma famille à Gaza : neuf personnes sous une tente déchirée, dans le froid. "
            "Je vous écris une seule dernière fois, au cas où mon premier message se serait perdu. Je ne vous écrirai plus ensuite.\n\n"
            "Notre collecte : {donate}\nNotre histoire : {site}\n\nMerci,\nMuatsem Hateem"),
},
"nl": {
 "subject": "Negen mensen in één gescheurde tent in Gaza: een verzoek aan {name}",
 "follow_subject": "Re: Negen mensen in één gescheurde tent in Gaza: een verzoek aan {name}",
 "hello": "Beste team van {name},",
 "story": ("mijn naam is Muatsem Hateem en ik schrijf u vanuit Gaza. Wij zijn met negen mensen, mijn familie en onze grootmoeder, "
           "en we wonen samen in één gescheurde tent. We zijn acht keer ontheemd geraakt en ons huis in Rafah bestaat niet meer. "
           "We hebben geen elektriciteit, water halen kost vaak zo'n zes uur per dag, en mijn zus leeft met één nier en heeft medicijnen nodig "
           "die bijna niet te krijgen zijn. We zijn bang voor de winter."),
 "ask": {
  "mosque": "Als u het gepast vindt: zou u onze inzameling willen delen met uw gemeenschap, bijvoorbeeld in uw nieuwsbrief, een WhatsApp-groep of na het vrijdaggebed?",
  "church": "Ik weet dat uw gemeenschap om mensen in nood geeft. Als het voor u goed voelt: zou u onze inzameling willen delen met uw leden of in uw nieuwsbrief?",
  "business": "Als u daartoe bereid bent: zou u onze inzameling willen delen met uw klanten, bijvoorbeeld met de link bij de kassa of op uw sociale media?",
  "community": "Als het u past: zou u onze inzameling willen delen met uw leden of in uw groepen?"},
 "links": "Onze inzameling: {donate}\nOns verhaal en foto's: {site}",
 "thanks": "Dank u wel voor het lezen.",
 "optout": "Wilt u liever niets meer van mij horen, antwoord dan gewoon \"nee\" en ik schrijf u niet meer.",
 "sign": "Muatsem Hateem\n(De donaties worden ingezameld met hulp van DelgadoSilva in Spanje.)",
 "follow": ("Beste team van {name},\n\nvorige week schreef ik u over mijn familie in Gaza: negen mensen in één gescheurde tent, in de kou. "
            "Ik schrijf alleen nog deze ene keer, voor het geval mijn eerste bericht verloren is gegaan. Daarna schrijf ik niet meer.\n\n"
            "Onze inzameling: {donate}\nOns verhaal: {site}\n\nDank u,\nMuatsem Hateem"),
},
"es": {
 "subject": "Nueve personas en una tienda rota en Gaza: una petición a {name}",
 "follow_subject": "Re: Nueve personas en una tienda rota en Gaza: una petición a {name}",
 "hello": "Estimado equipo de {name}:",
 "story": ("Me llamo Muatsem Hateem y les escribo desde Gaza. Somos nueve personas, mi familia y nuestra abuela, "
           "y vivimos juntos en una sola tienda de campaña rota. Nos han desplazado ocho veces y nuestra casa en Rafah ya no existe. "
           "No tenemos electricidad, conseguir agua puede llevar unas seis horas al día, y mi hermana vive con un solo riñón y necesita "
           "medicamentos muy difíciles de conseguir. Tenemos miedo del invierno."),
 "ask": {
  "mosque": "Si les parece adecuado, ¿podrían compartir nuestra campaña con su comunidad, por ejemplo en su boletín, en un grupo de WhatsApp o después de la oración del viernes?",
  "church": "Sé que su comunidad se preocupa por las personas necesitadas. Si les parece bien, ¿podrían compartir nuestra campaña con sus miembros o en su boletín?",
  "business": "Si están dispuestos, ¿podrían compartir nuestra campaña con sus clientes, por ejemplo con el enlace en el mostrador o en sus redes sociales?",
  "community": "Si les parece bien, ¿podrían compartir nuestra campaña con sus miembros o en sus grupos?"},
 "links": "Nuestra campaña: {donate}\nNuestra historia y fotos: {site}",
 "thanks": "Gracias por leer.",
 "optout": "Si prefieren no recibir más mensajes míos, respondan simplemente \"no\" y no volveré a escribirles.",
 "sign": "Muatsem Hateem\n(Las donaciones se recogen con la ayuda de DelgadoSilva, en España.)",
 "follow": ("Estimado equipo de {name}:\n\nLes escribí la semana pasada sobre mi familia en Gaza: nueve personas en una tienda rota, con frío. "
            "Les escribo solo una vez más, por si mi primer mensaje se perdió. Después no volveré a escribirles.\n\n"
            "Nuestra campaña: {donate}\nNuestra historia: {site}\n\nGracias,\nMuatsem Hateem"),
},
"it": {
 "subject": "Nove persone in una tenda strappata a Gaza: una richiesta a {name}",
 "follow_subject": "Re: Nove persone in una tenda strappata a Gaza: una richiesta a {name}",
 "hello": "Gentile team di {name},",
 "story": ("mi chiamo Muatsem Hateem e vi scrivo da Gaza. Siamo nove persone, la mia famiglia e nostra nonna, "
           "e viviamo insieme in un'unica tenda strappata. Siamo stati sfollati otto volte e la nostra casa a Rafah non c'è più. "
           "Non abbiamo elettricità, procurarsi l'acqua può richiedere circa sei ore al giorno, e mia sorella vive con un solo rene "
           "e ha bisogno di medicine molto difficili da trovare. Abbiamo paura dell'inverno."),
 "ask": {
  "mosque": "Se vi sembra opportuno, potreste condividere la nostra raccolta fondi con la vostra comunità, per esempio nella newsletter, in un gruppo WhatsApp o dopo la preghiera del venerdì?",
  "church": "So che la vostra comunità si prende cura di chi è nel bisogno. Se vi sembra giusto, potreste condividere la nostra raccolta fondi con i vostri membri o nel vostro bollettino?",
  "business": "Se siete disposti, potreste condividere la nostra raccolta fondi con i vostri clienti, per esempio con il link alla cassa o sui vostri social?",
  "community": "Se vi va, potreste condividere la nostra raccolta fondi con i vostri membri o nei vostri gruppi?"},
 "links": "La nostra raccolta fondi: {donate}\nLa nostra storia e le foto: {site}",
 "thanks": "Grazie per aver letto.",
 "optout": "Se preferite non ricevere altri messaggi da me, rispondete semplicemente \"no\" e non vi scriverò più.",
 "sign": "Muatsem Hateem\n(Le donazioni sono raccolte con l'aiuto di DelgadoSilva, in Spagna.)",
 "follow": ("Gentile team di {name},\n\nvi ho scritto la settimana scorsa a proposito della mia famiglia a Gaza: nove persone in una tenda strappata, al freddo. "
            "Vi scrivo solo un'ultima volta, nel caso il mio primo messaggio sia andato perso. Poi non vi scriverò più.\n\n"
            "La nostra raccolta fondi: {donate}\nLa nostra storia: {site}\n\nGrazie,\nMuatsem Hateem"),
},
}

# Short Arabic opening for mosques, Arab businesses and Arab community groups.
AR = ("السلام عليكم،\n"
      "أنا معتصم حاتم من غزة. نحن تسعة أشخاص، عائلتي وجدتنا، نعيش في خيمة واحدة ممزقة. "
      "نزحنا ثماني مرات وبيتنا في رفح لم يعد موجودًا. أختي تعيش بكلية واحدة وتحتاج دواءً يصعب الحصول عليه، ونخاف من الشتاء. "
      "إذا رأيتم ذلك مناسبًا، نرجو مشاركة حملتنا مع من تعرفون: {donate}\n"
      "وإذا لم ترغبوا بأي رسالة أخرى، ردّوا بكلمة \"لا\" ولن أراسلكم مرة أخرى.")

AR_FOLLOW = ("السلام عليكم،\nراسلتكم الأسبوع الماضي عن عائلتي في غزة. أكتب مرة أخيرة فقط في حال ضاعت رسالتي الأولى: {donate}")


def build(lang, category, name, donate, site, arabic=False):
    t = T.get(lang, T["en"])
    f = dict(name=name, donate=donate, site=site)
    parts = []
    if arabic:
        parts += [AR.format(**f), "-" * 20]
    parts += [t["hello"].format(**f), t["story"], t["ask"][category], t["links"].format(**f),
              t["thanks"] + " " + t["optout"], t["sign"]]
    return t["subject"].format(**f), "\n\n".join(parts) + "\n"


def build_follow(lang, name, donate, site, arabic=False):
    t = T.get(lang, T["en"])
    f = dict(name=name, donate=donate, site=site)
    body = t["follow"].format(**f)
    if arabic:
        body = AR_FOLLOW.format(**f) + "\n\n" + "-" * 20 + "\n\n" + body
    return t["follow_subject"].format(**f), body + "\n"
