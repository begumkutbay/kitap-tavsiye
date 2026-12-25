"""Uygulamayla gelen başlangıç kataloğu.

Yıllar eserin ilk yayımlanma yılıdır. Sayfa sayısı ve ISBN baskıya göre
değiştiği için burada verilmez.
"""

from .model import Kitap

_VERI = [
    # başlık, yazar, yıl, kategori, etiketler, açıklama
    ("Şeker Portakalı", "José Mauro de Vasconcelos", 1968, "Roman", "çocukluk|yoksulluk|dostluk", "Brezilya'nın yoksul bir mahallesinde yaşayan küçük Zezé'nin hikâyesi."),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", 1943, "Roman", "aşk|yalnızlık|Türk edebiyatı", "Raif Efendi'nin Berlin'de yaşadığı ve ömrünü belirleyen aşkı."),
    ("Kuyucaklı Yusuf", "Sabahattin Ali", 1937, "Roman", "aşk|toplum|Türk edebiyatı", "Kasaba düzenine sığmayan Yusuf'un adaletsizlikle çatışması."),
    ("İçimizdeki Şeytan", "Sabahattin Ali", 1940, "Roman", "aşk|psikoloji|Türk edebiyatı", "Ömer ile Macide'nin ilişkisi ve insanın kendi zaaflarıyla hesaplaşması."),
    ("Çalıkuşu", "Reşat Nuri Güntekin", 1922, "Roman", "aşk|Anadolu|Türk edebiyatı", "Genç öğretmen Feride'nin Anadolu'daki mücadelesi."),
    ("İnce Memed", "Yaşar Kemal", 1955, "Roman", "Anadolu|adalet|Türk edebiyatı", "Çukurova'da ağalık düzenine başkaldıran Memed'in destanı."),
    ("Tutunamayanlar", "Oğuz Atay", 1972, "Roman", "yalnızlık|modernizm|Türk edebiyatı", "Turgut Özben'in, arkadaşı Selim'in izini sürerken kendini sorgulaması."),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", 1961, "Roman", "hiciv|toplum|Türk edebiyatı", "Hayri İrdal'ın gözünden, modernleşmenin tuhaflıkları."),
    ("Huzur", "Ahmet Hamdi Tanpınar", 1949, "Roman", "aşk|İstanbul|Türk edebiyatı", "Savaşın eşiğindeki İstanbul'da Mümtaz ile Nuran'ın aşkı."),
    ("Simyacı", "Paulo Coelho", 1988, "Roman", "yolculuk|kendini arama", "Çoban Santiago'nun hazine ararken kendini bulduğu yolculuk."),
    ("Suç ve Ceza", "Fyodor Dostoyevski", 1866, "Klasik", "psikoloji|suç|Rus edebiyatı", "Raskolnikov'un işlediği cinayet ve ardından gelen vicdan azabı."),
    ("Karamazov Kardeşler", "Fyodor Dostoyevski", 1880, "Klasik", "aile|inanç|suç|Rus edebiyatı", "Bir baba cinayeti etrafında üç kardeşin ahlak ve inanç çatışması."),
    ("Yeraltından Notlar", "Fyodor Dostoyevski", 1864, "Klasik", "psikoloji|yalnızlık|Rus edebiyatı", "Toplumdan kopmuş bir adamın öfkeli ve dürüst iç dökümü."),
    ("Savaş ve Barış", "Lev Tolstoy", 1869, "Klasik", "savaş|aile|Rus edebiyatı", "Napolyon'un Rusya seferi sırasında birkaç ailenin yaşamı."),
    ("Anna Karenina", "Lev Tolstoy", 1878, "Klasik", "aşk|toplum|Rus edebiyatı", "Yasak bir aşkın ve onu yargılayan toplumun romanı."),
    ("Sefiller", "Victor Hugo", 1862, "Klasik", "adalet|yoksulluk|toplum", "Eski kürek mahkûmu Jean Valjean'ın yeni bir hayat kurma çabası."),
    ("Dönüşüm", "Franz Kafka", 1915, "Klasik", "yalnızlık|aile|modernizm", "Bir sabah böceğe dönüşmüş olarak uyanan Gregor Samsa."),
    ("Gurur ve Önyargı", "Jane Austen", 1813, "Klasik", "aşk|aile|toplum", "Elizabeth Bennet ile Bay Darcy'nin birbirini yanlış tanıması."),
    ("Satranç", "Stefan Zweig", 1942, "Klasik", "psikoloji|savaş", "Bir gemide oynanan satranç ve tek kişilik hücrenin izleri."),
    ("Da Vinci Şifresi", "Dan Brown", 2003, "Polisiye", "gizem|macera|sanat tarihi", "Simgebilimci Robert Langdon'ın Louvre'daki cinayetle başlayan macerası."),
    ("Melekler ve Şeytanlar", "Dan Brown", 2000, "Polisiye", "gizem|macera|sanat tarihi", "Langdon'ın Roma'da zamana karşı yürüttüğü ilk macerası."),
    ("Doğu Ekspresinde Cinayet", "Agatha Christie", 1934, "Polisiye", "gizem|dedektif|suç", "Karda mahsur kalan trende Hercule Poirot'nun çözdüğü cinayet."),
    ("On Kişiydiler", "Agatha Christie", 1939, "Polisiye", "gizem|suç|gerilim", "Bir adaya çağrılan on kişi birer birer ölür."),
    ("Gülün Adı", "Umberto Eco", 1980, "Polisiye", "gizem|dedektif|Orta Çağ", "Bir Orta Çağ manastırında peş peşe gelen ölümlerin soruşturması."),
    ("Beyoğlu Rapsodisi", "Ahmet Ümit", 2003, "Polisiye", "gizem|İstanbul|Türk edebiyatı", "Beyoğlu'nda büyüyen üç arkadaşın bir cinayetle sarsılan dostluğu."),
    ("İstanbul Hatırası", "Ahmet Ümit", 2010, "Polisiye", "gizem|İstanbul|dedektif|Türk edebiyatı", "Başkomser Nevzat, kentin tarihiyle örülü cinayetlerin peşinde."),
    ("Dune", "Frank Herbert", 1965, "Bilim Kurgu", "uzay|siyaset|macera", "Çöl gezegeni Arrakis'te güç, inanç ve hayatta kalma savaşı."),
    ("Vakıf", "Isaac Asimov", 1951, "Bilim Kurgu", "uzay|siyaset", "Çöken bir galaksi imparatorluğunda bilgiyi kurtarma planı."),
    ("Ben, Robot", "Isaac Asimov", 1950, "Bilim Kurgu", "yapay zekâ|etik", "Üç Robot Yasası ve yasaların beklenmedik sonuçları."),
    ("1984", "George Orwell", 1949, "Bilim Kurgu", "distopya|siyaset|toplum", "Her şeyi izleyen bir iktidara karşı Winston Smith."),
    ("Cesur Yeni Dünya", "Aldous Huxley", 1932, "Bilim Kurgu", "distopya|toplum|etik", "Mutluluğun üretildiği, özgürlüğün unutulduğu bir gelecek."),
    ("Fahrenheit 451", "Ray Bradbury", 1953, "Bilim Kurgu", "distopya|toplum|kitaplar", "Kitapların yakıldığı bir dünyada itfaiyeci Montag'ın uyanışı."),
    ("Otostopçunun Galaksi Rehberi", "Douglas Adams", 1979, "Bilim Kurgu", "uzay|mizah|macera", "Dünya yıkılınca galakside yollara düşen Arthur Dent."),
    ("Hobbit", "J.R.R. Tolkien", 1937, "Fantastik", "macera|yolculuk|dostluk", "Bilbo Baggins'in on üç cüceyle çıktığı ejderha macerası."),
    ("Yüzük Kardeşliği", "J.R.R. Tolkien", 1954, "Fantastik", "macera|yolculuk|dostluk|savaş", "Tek Yüzük'ü yok etmek için yola çıkan dokuz yoldaş."),
    ("Yerdeniz Büyücüsü", "Ursula K. Le Guin", 1968, "Fantastik", "büyü|kendini arama", "Genç büyücü Ged'in kendi gölgesiyle yüzleşmesi."),
    ("Harry Potter ve Felsefe Taşı", "J.K. Rowling", 1997, "Fantastik", "büyü|dostluk|macera", "On bir yaşındaki Harry'nin büyücülük okulundaki ilk yılı."),
    ("İknanın Psikolojisi", "Robert B. Cialdini", 1984, "Kişisel Gelişim", "psikoloji|iletişim", "İnsanların neden evet dediğini açıklayan ilkeler."),
    ("Atomik Alışkanlıklar", "James Clear", 2018, "Kişisel Gelişim", "alışkanlık|verimlilik", "Küçük değişikliklerle kalıcı alışkanlık kurma yöntemi."),
    ("Hızlı ve Yavaş Düşünme", "Daniel Kahneman", 2011, "Kişisel Gelişim", "psikoloji|karar verme", "Zihnin iki düşünme biçimi ve bizi yanıltan kestirmeler."),
    ("İnsanın Anlam Arayışı", "Viktor E. Frankl", 1946, "Kişisel Gelişim", "psikoloji|savaş|kendini arama", "Toplama kampından sağ çıkan bir psikiyatrın anlam üzerine düşünceleri."),
    ("Nutuk", "Mustafa Kemal Atatürk", 1927, "Tarih", "Türkiye tarihi|savaş|siyaset", "Kurtuluş Savaşı ve Cumhuriyet'in kuruluşunun birinci ağızdan anlatımı."),
    ("Hayvanlardan Tanrılara: Sapiens", "Yuval Noah Harari", 2011, "Tarih", "insanlık tarihi|toplum", "İnsan türünün avcı-toplayıcılıktan bugüne kısa tarihi."),
    ("Tüfek, Mikrop ve Çelik", "Jared Diamond", 1997, "Tarih", "insanlık tarihi|coğrafya", "Toplumların neden farklı hızlarda geliştiğine coğrafi bir açıklama."),
    ("Küçük Prens", "Antoine de Saint-Exupéry", 1943, "Çocuk", "dostluk|yolculuk|kendini arama", "Çöle düşen pilotun küçük bir prensle karşılaşması."),
    ("Momo", "Michael Ende", 1973, "Çocuk", "dostluk|zaman|büyü", "İnsanların zamanını çalan duman adamlara karşı Momo."),
    ("Küçük Kara Balık", "Samed Behrengi", 1968, "Çocuk", "yolculuk|özgürlük", "Derenin sonunu merak edip yola çıkan küçük balık."),
]

KATALOG = [
    Kitap(baslik=b, yazar=y, yil=yil, kategori=k, etiketler=e.split("|"), aciklama=a, kaynak="katalog")
    for b, y, yil, k, e, a in _VERI
]
