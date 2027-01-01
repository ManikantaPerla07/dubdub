"""Generate the bundled offline news corpus under data/sample_news/.

These days are SYNTHETIC demo news (fictional people/events, example.com URLs,
in the same spirit as the sample puzzle in the assignment brief). They exist so
`python run.py --offline` always runs end-to-end with no network or API key and
so the 5 learning rounds each have a different dated day. The live path
(BBC RSS / GDELT / Guardian) is used instead whenever --offline is not passed
and a fetch succeeds; see news.py.

Each article: (topic, headline, body, slug)
Body sentences deliberately mention entities mid-sentence so the extractor
in entities.py finds them the same way it finds entities in real copy.
"""
import json
from pathlib import Path

DAYS = {
"2026-12-24": [
 ("sports","Kohli century guides India to series win over Australia",
  "Virat Kohli scored an unbeaten century as India beat Australia in Mumbai. The chase reached its target with eleven balls to spare at the Wankhede Stadium.","kohli-century-india"),
 ("sports","Arsenal beat Chelsea in late London derby thriller",
  "Arsenal scored twice in the final ten minutes to defeat Chelsea at the Emirates. Bukayo Saka created both goals in a frantic finish in London.","arsenal-chelsea-derby"),
 ("sports","Fury retains heavyweight belt after twelve-round Paris fight",
  "The heavyweight champion retained his belt after a twelve-round fight in Paris. Tyson Fury won on points against the challenger from Manchester.","fury-paris-belt"),
 ("entertainment","Space drama trailer breaks one-day viewing record",
  "The trailer for the space drama Mission Horizon broke a one-day viewing record. Studio Nova said the preview was watched forty million times in a day.","space-drama-trailer"),
 ("entertainment","Aria Vale album tops charts in twelve countries",
  "Singer Aria Vale released the album Midnight Rivers to instant success. The record reached number one in twelve countries including Canada.","aria-vale-album"),
 ("entertainment","Daniel Rhodes wins best actor award at Cannes",
  "Daniel Rhodes won best actor at Cannes for his role in The Last Lighthouse. The jury praised his quiet performance as a lighthouse keeper from Norway.","rhodes-cannes-award"),
 ("current_affairs","Parliament passes landmark digital privacy bill",
  "Parliament approved the Digital Privacy Bill after a long debate in Westminster. Ministers said the law gives citizens stronger control over personal data.","parliament-privacy-bill"),
 ("current_affairs","Central bank cuts interest rates for third time this year",
  "The central bank cut interest rates by a quarter point in Frankfurt. Governor Elena Marsh said inflation is finally cooling across Europe.","central-bank-rate-cut"),
 ("current_affairs","Startup OrbitAI raises funds to build safer chatbots",
  "Startup OrbitAI raised eighty million dollars to build safer chatbots. Founder Priya Nair said the new system will be tested in hospitals in Toronto.","orbitai-funding"),
],
"2026-12-25": [
 ("sports","India clinch T20 series with win over England in Chennai",
  "India sealed the series by beating England in Chennai on Tuesday. Captain Rohit Sharma praised the bowlers from Chennai after the win.","india-t20-england"),
 ("sports","Liverpool edge Manchester City in five-goal Anfield classic",
  "Liverpool beat Manchester City in a five-goal thriller at Anfield. Mohamed Salah scored the winner after a counterattack involving Darwin Nunez.","liverpool-city-anfield"),
 ("sports","Gukesh stuns world champion in chess thriller in Oslo",
  "Teenager Gukesh Dommaraju defeated the world champion in Oslo. The victory in Norway moved the young Indian star up the global rankings.","gukesh-oslo-chess"),
 ("entertainment","Leonardo DiCaprio film premieres to standing ovation in Venice",
  "The new film from Leonardo DiCaprio received a long standing ovation in Venice. Critics called it the finest work of the festival in Italy.","dicaprio-venice-premiere"),
 ("entertainment","Taylor Swift announces surprise album recorded in Nashville",
  "Taylor Swift announced a surprise album recorded in Nashville. The singer said the songs were written during quiet weeks in Tennessee.","swift-nashville-album"),
 ("entertainment","Bafta honour for veteran actor Helen Mirren in London",
  "Helen Mirren received a Bafta honour at a ceremony in London. The veteran actor thanked directors from stage in the capital.","mirren-bafta-honour"),
 ("current_affairs","Senate approves sweeping housing plan for young families",
  "The Senate approved a housing plan aimed at young families in the suburbs. Senator Claire Dubois said rents in cities like Lyon remain too high.","senate-housing-plan"),
 ("current_affairs","Tech giant Nimbus unveils chip faster than rivals in California",
  "Nimbus unveiled a chip that it says outperforms rivals in California. Chief executive Martin Cole demonstrated the processor in San Jose.","nimbus-chip-unveil"),
 ("current_affairs","Oil prices fall as Opec signals higher output from Riyadh",
  "Oil prices fell after ministers from Opec signalled higher output from Riyadh. Analysts in Vienna expect supply to rise through the spring.","opec-oil-prices"),
],
"2026-12-26": [
 ("sports","Cricket Australia name young captain for Ashes series in Sydney",
  "Cricket Australia named a young captain for the Ashes series in Sydney. The selectors backed the opener from Perth to lead the side.","australia-ashes-captain"),
 ("sports","Real Madrid sign teenage striker from Brazil for record fee",
  "Real Madrid signed a teenage striker from Brazil for a record fee. The forward from Sao Paulo will join the club in Madrid next summer.","madrid-brazil-striker"),
 ("sports","Olympic sprinter breaks national record at Diamond League in Zurich",
  "An Olympic sprinter broke the national record at the Diamond League meeting in Zurich. The athlete from Kenya ran the final straight in Switzerland.","sprinter-zurich-record"),
 ("entertainment","Indie film shot in Iceland wins top prize at Sundance",
  "An indie film shot in Iceland won the top prize at Sundance. Director Freya Lindqvist filmed the whole story near a fjord in Norway.","iceland-sundance-film"),
 ("entertainment","K-pop group BTS break streaming record with new single",
  "K-pop group BTS broke a streaming record with their new single. Fans in Seoul streamed the song more than fifty million times.","bts-streaming-record"),
 ("entertainment","West End musical Hamilton extends run to next spring",
  "The West End production of Hamilton extended its run until next spring. Producers in London said demand for tickets remains exceptionally strong.","hamilton-west-end"),
 ("current_affairs","Budget surplus narrows as defence spending rises in Canberra",
  "The budget surplus narrowed as defence spending rose in Canberra. Treasurer Josh Callaghan blamed higher costs for ships built in Adelaide.","canberra-budget-surplus"),
 ("current_affairs","Airline Meridian orders fifty planes in deal with Airbus in Toulouse",
  "Airline Meridian ordered fifty planes from Airbus in a deal signed in Toulouse. The carrier said the jets will serve routes from Dublin to Lisbon.","meridian-airbus-order"),
 ("current_affairs","Scientists in Geneva report breakthrough in fusion experiment",
  "Scientists in Geneva reported a breakthrough in a fusion experiment. The team at CERN held the hot plasma longer than any rival laboratory in Europe.","geneva-fusion-breakthrough"),
],
"2026-12-27": [
 ("sports","India women beat Australia women in ODI thriller at Eden Gardens",
  "India women defeated Australia in a thrilling match at Eden Gardens in Kolkata. Smriti Mandhana anchored the chase for the home side in Bengal.","india-women-eden-gardens"),
 ("sports","Inter Milan top Serie A after win over Juventus in Turin",
  "Inter Milan moved top of Serie A by beating Juventus in Turin. A late header from the captain settled the derby of Italy in Milan.","inter-juventus-turin"),
 ("sports","Tennis star Coco Gauff reaches final at French Open in Paris",
  "Coco Gauff reached the final at Roland Garros in Paris. The American star beat the defending champion from Madrid in straight sets at the French Open.","gauff-french-open-final"),
 ("entertainment","Album of the year goes to jazz pianist from New Orleans",
  "The album award went to a jazz pianist from New Orleans. Marcus Bell recorded the winning songs in a small studio in Louisiana.","jazz-new-orleans-album"),
 ("entertainment","Streaming giant Netflix commissions drama series set in Tokyo",
  "Netflix commissioned a drama series set in Tokyo. The show will be filmed with actors from Osaka and directed by Kenji Mori.","netflix-tokyo-drama"),
 ("entertainment","Singer Adele sells out eleven nights at Wembley Stadium",
  "Adele sold out eleven consecutive nights at Wembley Stadium. Fans travelled to London from Ireland and France for the concerts.","adele-wembley-nights"),
 ("current_affairs","European leaders agree migration pact after marathon summit in Brussels",
  "European leaders agreed a migration pact after a marathon summit in Brussels. Diplomats said the Belgian capital hosted talks lasting two days.","brussels-migration-pact"),
 ("current_affairs","Bank of England holds rates steady as inflation cools in London",
  "The Bank of England held interest rates steady in London. Governor Andrew Bailey said borrowing costs may fall if prices keep cooling in Britain.","bank-england-holds-rates"),
 ("current_affairs","Electric car maker Volta opens giant battery plant in Gdansk",
  "Volta opened a battery plant in Gdansk that will employ three thousand people. The factory in Poland will supply cars built in Germany and Sweden.","volta-gdansk-battery"),
],
"2026-12-28": [
 ("sports","Pakistan pace attack too strong for New Zealand in Lahore test",
  "Pakistan bowled out New Zealand cheaply in Lahore to win the test. Shaheen Afridi led the pace attack for the home side in Punjab.","pakistan-lahore-test"),
 ("sports","Formula One champion Verstappen wins season opener in Bahrain",
  "Max Verstappen won the season opener in Bahrain for Red Bull. The champion finished ahead of Norris after a calm drive in Sakhir.","verstappen-bahrain-opener"),
 ("sports","Boxing promoter announces title fight in Las Vegas next autumn",
  "A boxing promoter announced a title fight in Las Vegas next autumn. The bout at the MGM Grand will feature champions from Mexico and Japan.","boxing-las-vegas-fight"),
 ("entertainment","Film festival in Berlin honours director from Romania",
  "The festival in Berlin honoured a director from Romania. Ada Popescu received the prize for a film about fishermen in the Danube delta.","berlin-festival-romania"),
 ("entertainment","Pop star Dua Lipa releases surprise single recorded in Pristina",
  "Dua Lipa released a surprise single she recorded in Pristina. The singer wrote the chorus with producers from Kosovo in a studio in the capital.","dua-pristina-single"),
 ("entertainment","Museum exhibition on Picasso breaks visitor record in Madrid",
  "An exhibition on Picasso broke the visitor record at a museum in Madrid. The Prado in Spain welcomed crowds from Barcelona and Valencia.","picasso-madrid-exhibition"),
 ("current_affairs","Trade deal between Canada and Britain signed in Ottawa",
  "Canada and Britain signed a trade deal in Ottawa. The agreement lets farmers in Ontario export wheat to mills in Yorkshire.","canada-britain-trade"),
 ("current_affairs","Pharma giant Novartis trials Alzheimer drug in Basel hospitals",
  "Novartis began trials of an Alzheimer drug in hospitals in Basel. Doctors in Switzerland said early results from Zurich look encouraging.","novartis-alzheimer-trial"),
 ("current_affairs","City of Copenhagen bans cars from historic centre next year",
  "Copenhagen will ban cars from its historic centre next year. The mayor of the Danish capital said buses from Sweden will still serve the old town.","copenhagen-car-ban"),
],
"2026-12-29": [
 ("sports","Sharma ton powers Mumbai Indians to IPL final in Chennai",
  "Rohit Sharma scored a century as Mumbai Indians reached the IPL final in Chennai. The captain thanked fans in Mumbai after the chase in Tamil Nadu.","sharma-ipl-final"),
 ("sports","Celtic beat Rangers in Glasgow derby to stay top of league",
  "Celtic defeated Rangers in the Glasgow derby to stay top of the league. A goal from the Japanese midfielder settled the match in Scotland.","celtic-rangers-derby"),
 ("sports","Marathon runner Kiprop shatters course record in Boston",
  "Felix Kiprop shattered the course record at the Boston marathon. The Kenyan runner finished ahead of athletes from Ethiopia and Uganda in Massachusetts.","kiprop-boston-marathon"),
 ("entertainment","Oscar buzz grows for film shot entirely in Morocco desert",
  "Oscar buzz is growing for a film shot entirely in the desert of Morocco. Director Youssef Amrani filmed the epic near Merzouga with actors from Casablanca.","morocco-oscar-film"),
 ("entertainment","Rock band Coldplay announce stadium tour across Europe and Asia",
  "Coldplay announced a stadium tour across Europe and Asia. Chris Martin said the band will play in Berlin, Paris, Tokyo and Seoul.","coldplay-stadium-tour"),
 ("entertainment","Novel by Nigerian author wins global fiction prize in Lagos",
  "A novel by a Nigerian author won a global fiction prize in Lagos. Adaeze Okafor wrote the story about traders in Kano and students in Enugu.","okafor-lagos-novel"),
 ("current_affairs","Finance ministers meet in Davos to tackle sovereign debt",
  "Finance ministers met in Davos to discuss sovereign debt. The Swiss resort hosted bankers from Zurich and officials from Argentina.","davos-debt-meeting"),
 ("current_affairs","Solar farm in Rajasthan to power a million homes in India",
  "A solar farm in Rajasthan will power a million homes in India. Engineers near Jodhpur said the park is among the largest in Asia.","rajasthan-solar-farm"),
 ("current_affairs","Chip designer in Cambridge unveils tiny processor for medical devices",
  "A chip designer in Cambridge unveiled a tiny processor for medical devices. The firm in England said hospitals in Leeds will test the technology.","cambridge-chip-device"),
],
"2026-12-30": [
 ("sports","India seal series in Ranchi as Bumrah takes five wickets",
  "Jasprit Bumrah took five wickets as India sealed the series in Ranchi. The fast bowler from Ahmedabad led the attack against England in Jharkhand.","bumrah-ranchi-five-for"),
 ("sports","Basketball star Wembanyama dazzles crowd in San Antonio",
  "Victor Wembanyama dazzled the crowd in San Antonio with a triple-double. The French star plays for the Spurs in Texas of the United States.","wembanyama-san-antonio"),
 ("sports","Skier Shiffrin wins slalom again at World Cup in Austria",
  "Mikaela Shiffrin won the slalom again at the World Cup in Austria. The American skier dominated the slope in Flachau ahead of rivals from Switzerland.","shiffrin-austria-slalom"),
 ("entertainment","Trailer for space sequel Voyager breaks opening day record",
  "The trailer for the sequel Voyager broke the opening day record. Studio officials in Los Angeles said fans watched it across California and Canada.","voyager-trailer-record"),
 ("entertainment","Singer Billie Eilish announces arena tour starting in Dublin",
  "Billie Eilish announced an arena tour starting in Dublin. The singer will sing in Ireland before travelling to Manchester and London.","eilish-dublin-tour"),
 ("entertainment","Actor Timothee Chalamet to star in film about Bob Dylan",
  "Timothee Chalamet will star as a young Bob Dylan in a new film. The actor from New York learned guitar in Minnesota for the role.","chalamet-dylan-film"),
 ("current_affairs","Parliament in Wellington approves climate law after heated debate",
  "Parliament in Wellington approved a climate law after a heated debate. Ministers in New Zealand said farms near Hamilton must cut emissions.","wellington-climate-law"),
 ("current_affairs","Central bank in Tokyo signals rate rise as yen strengthens",
  "The central bank in Tokyo signalled a rate rise as the yen strengthened. Officials in Japan said prices in Osaka are rising above target.","tokyo-rate-signal"),
 ("current_affairs","Startup in Nairobi builds payment app for farmers in Kenya",
  "A startup in Nairobi built a payment app for farmers in Kenya. Founder Wanjiru Kamau said traders in Mombasa already use the service daily.","nairobi-farmer-payments"),
],
"2026-12-31": [
 ("sports","Australia win Boxing Day test at Melbourne Cricket Ground",
  "Australia won the Boxing Day test at the Melbourne Cricket Ground. Pat Cummins led the attack on the final day in Victoria before crowds from Sydney.","australia-boxing-day-test"),
 ("sports","Football club Newcastle sign striker from Sweden in record deal",
  "Newcastle signed a striker from Sweden in a record deal. The forward from Stockholm will play at St James Park in the north of England.","newcastle-swedish-striker"),
 ("sports","Athlete Hassan completes double at European championships in Rome",
  "Sifan Hassan completed a long-distance double at the championships in Rome. The Dutch athlete won gold ahead of runners from Italy and Spain.","hassan-rome-double"),
 ("entertainment","Festival film from Finland charms critics in Cannes again",
  "A film from Finland charmed critics in Cannes again this year. Director Aki Lindholm shot the comedy in Helsinki and Tampere during winter.","finland-cannes-film"),
 ("entertainment","Pop duo from Sweden release album recorded on island of Gotland",
  "A pop duo from Sweden released an album recorded on the island of Gotland. The brothers from Gothenburg wrote the songs during a summer in Visby.","swedish-duo-gotland"),
 ("entertainment","Streamer announces live concert from rooftop in New York",
  "A streamer announced a live concert from a rooftop in New York. The artist from Brooklyn will perform in Manhattan for fans across America.","rooftop-new-york-concert"),
 ("current_affairs","Summit in Reykjavik agrees Arctic shipping rules with Norway",
  "Leaders meeting in Reykjavik agreed Arctic shipping rules with Norway. Iceland hosted diplomats from Oslo and Ottawa in the far north.","reykjavik-arctic-rules"),
 ("current_affairs","Retail giant Tesco creates thousands of jobs in Leeds warehouses",
  "Tesco created thousands of jobs in warehouses near Leeds. The retailer said distribution centres in Yorkshire will hire staff from Bradford.","tesco-leeds-jobs"),
 ("current_affairs","Research vessel reaches North Pole in expedition from Tromso",
  "A research vessel reached the North Pole on an expedition from Tromso. Scientists from Norway measured ice near Svalbard during the voyage.","tromso-north-pole-vessel"),
],
}

def main():
    out = Path(__file__).resolve().parent.parent / "data" / "sample_news"
    out.mkdir(parents=True, exist_ok=True)
    for date, articles in DAYS.items():
        payload = []
        for topic, headline, body, slug in articles:
            payload.append({
                "title": headline,
                "url": f"https://example.com/news/{date}/{slug}",
                "published_date": date,
                "topic": topic,
                "body": body,
                "source": "bundled-demo-corpus",
            })
        (out / f"{date}.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
        print(date, len(payload), "articles")

if __name__ == "__main__":
    main()
