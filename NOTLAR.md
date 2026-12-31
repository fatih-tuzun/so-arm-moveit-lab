# SO-ARM100 MoveIt Notları

## Hata 1: İvme limiti
- **Hata mesajı:** `No acceleration limit was defined for joint shoulder_pan! You have to define acceleration limits in the URDF or joint_limits.yaml`
- **Neden oldu:** Dosyada `has_acceleration_limits: false` idi. OMPL yolu buldu, ama yola zaman ekleyen `AddTimeOptimalParameterization` aşaması ivme limiti olmadan süreyi hesaplayamadı.
- **Ne değiştirdim** (`src/so100_moveit_config/config/joint_limits.yaml`): Her joint için `max_velocity` altına şunu ekledim:
```yaml
    has_acceleration_limits: true
    max_acceleration: 1.0
```

## Hata 2: Controller action adresi
- **Hata mesajı:** `No action namespace specified for controller 'arm_controller' through parameter 'moveit_simple_controller_manager.arm_controller.action_ns'`
- **Neden oldu:** `arm_controller` çalışıyordu ama MoveIt onu tanımıyordu. MoveIt controller'a `/arm_controller/follow_joint_trajectory` adresinden ulaşır. Dosyada `action_ns` satırı eksik olduğu için adres tamamlanamadı ve MoveIt 0 controller tanıdı.
- **Ne değiştirdim** (`src/so100_moveit_config/config/moveit_controllers.yaml`): `arm_controller` bloğunda `type` satırının altına şunu ekledim:
```yaml
    action_ns: follow_joint_trajectory
    default: true
```

## Hata 3: Gripper controller tipi
- **Belirti:** Gripper için Plan çalışıyordu fakat Execute çalışmıyordu.
- **Neden oldu:** Controller tarafında gripper bir `GripperActionController`'dı ve `/gripper_controller/gripper_cmd` adresinde `GripperCommand` tipinde action sunuyordu. MoveIt ise `FollowJointTrajectory` bekliyordu. İki taraf uyuşmadı.
- **Ne değiştirdim** (`src/so100_moveit_config/config/moveit_controllers.yaml`): `gripper_controller` bloğunu şöyle yaptım:
```yaml
  gripper_controller:
    type: GripperCommand
    action_ns: gripper_cmd
    default: true
    joints:
      - gripper
```

## Öğrendiğim yöntem
1. Log'da önce ERROR seviyesindeki satırlara baktım.(ama sebep INFO satırında da olabilir.bu yüzden info satırlarına da bakmak gerekir.)
2. İlk hipotezim ("sorun home hedefinde") yanlış çıktı, çünkü `<random valid>` hedefi de hatalıydı.
3. Sorunun hangi aşamada olduğunu daralttım: önce Plan çalışmadı, onu düzeltince Execute çalışmadı.
4. Bu süreçte yapay zekadan yardım aldım; düzeltmeleri kendim uyguladım.

## Güvenlik ayarı: allow_nonzero_velocity_at_trajectory_end
- **Ne yapar:** bu ayar açık olduğunda son noktasında hız olan komutlar da alınabilir. kapalı olduğunda son noktasında hız varsa reddedilir.
- **Ben ne yaptım (ros2_controllers.yaml + allow_nonzero_velocity_at_trajectory_end: false):** son noktasında hareketin durmasını isteriz.
- **Nasıl test ettim:**Rviz açıkken ros2 action send_goalile hedef gönderdim fakat son noktasında hızı 0.2 verdim ve bunu kabul etmedi. Hızı sıfır olan aynı komut kabul edildi ve kol 3 saniyede hedefe gitti. yani hedef sonundaki hareketi reddetti.
- **Log'da gördüğüm:** 'Velocity of last trajectory point of joint shoulder_pan is not zero: 0.2'

## Preemption (öncelik alma)
- **Ne oldu:**random valid ile rota oluşturup başlattım ve o sırada terminalden nonzero velocity için kullandığım komutu 0.0 velocity olarak kullandım . Hemen random valid rotasını bırakıp gönderdiğim komuta döndü. 
- **Neden önemli (gerçek robotta):** ani verilen rota ve hareketler robot kolun sarsılmasına yol açabilir ve taşıdığı eşyaya zarar verebilir.

## Lesson: fix the cause, not the warning
- flake8 E305 asked for 2 blank lines; I indented the `if __name__` block instead, which silenced the warning but broke direct execution. Fixed by keeping it at top level with 2 blank lines.

## Açık konular
- moveit_py node exits with code -11 (segfault) after "Deleting MoveItCpp", even with robot.shutdown(). Happens after the motion finishes; motion is not affected. To investigate.
- When MoveItPy fails to start, the process exits cleanly; the crash only happens while deleting a MoveItCpp instance, so it is in moveit_py's teardown, not in our code.
- `ÇÖZÜLDÜ`: Launch dosyasındaki `name='ready_home'`, süreçteki bütün node'ları yeniden adlandırıyor (`-r __node:=ready_home`). Rclpy node'um da `ready_home` adını alıyor ve "Publisher already registered" uyarısı çıkıyor. Şimdilik zararsız, çözülecek.
- RViz, Planning Group değiştirirken bir kez -11 ile çöktü (29 Aralık). Tekrar ederse incele.
- `base` – `upper_arm` çarpışma kontrolü SRDF'te kapalı (Default). Üst kol tabana çarparsa planlayıcı görmez. Gerçek robottan önce kontrol et.
- `ÇÖZÜLDÜ`: OMPL yolları sık sık ValidateSolution'da reddediliyor. Şimdilik `max_attempts` ile yeniden deniyoruz. Asıl çözüm: OMPL'in yolu daha sık noktalarla kontrol etmesi.

## Fault injection test
- Deactivated arm_controller with `ros2 control set_controller_state arm_controller inactive`. Planning succeeded, execution returned ABORTED, and the sequence stopped before moving the gripper.

## Doğrulama ve güvenlik katmanları
- **Önce doğrula, sonra hareket et:** Dizideki her adımı (biçim, grup, poz) hareket başlamadan kontrol ediyorum. Hatalı bir adım varsa kol hiç kıpırdamıyor. Yoksa gerçek bir robotta kol yarım kalmış bir durumda kalabilir ya da etrafa zarar verebilir.
- **Savunma derinliği + DRY:** `is_valid_state` iki yerden çağrılıyor. `run_sequence` bütün diziyi baştan doğruluyor ("ya hep ya hiç"). `move_to_named_state` ise başka bir yerden çağrılırsa diye kendini ayrıca koruyor. Kontrol kodu tek fonksiyonda duruyor.
- **Grep tuzağı:** Test C'de `grep` filtresinde "not found" kelimesi yoktu, bu yüzden hata mesajı görünmedi. Hatayı kodda sandım, halbuki grep'teymiş. Ne arayacağımı bilmiyorsam önce filtresiz bakmalıyım.


## Araç kutusu

### ros2 interface
- `ros2 interface list`: ros2 de kullanılan iletişim tiplerinin isimlerini sıralar buradan kullanılacak iletişim tipi ismi kopyalanır ve interface show ile ayrıntılara bakılır. 
- `ros2 interface show <paket/msg/Ad>`: ros2 de kullandığımız interface'i bize tanımlamalarını ve hangi tip olacağını belirtir.
- `ros2 interface proto <paket/msg/Ad>`: ros2 de kullandığımız interface'in boş bir formunu  gösterir. bize de kodda nasıl yazacağımızı gösterir. Fakat burada sabit değerler gösterilmez.

- `tip ad` → yazacağımız verinin hangi tipte yazılması gerektiğini bize söyler(örn: float64). 
  
- girinti → Sağa kaymış satır, üstündeki satırın İÇİNDEDİR (klasör içindekidosya gibi). Kodda her içeri girişi nokta ile yazarım:
  Point position
      float64 x        →  pose.position.x
- `[]` → liste istediğini belirtir eğer proto ile bulundu ise o an boş olduğunu bildirir.
- `AD=değer` → AD sabit değeri ifade eder . 

### Terminalde arama
- `<komut> | grep <kelime>`: `|` soldaki komutun çıktısını ekrana yazmak yerine
  sağdaki komuta verir. `grep` de bu çıktıdan sadece içinde o kelime geçen
  satırları gösterir. Her komutla çalışır (ros2 interface list, ros2 node list,
  ros2 topic list...).
- `grep -i`: Büyük-küçük harf farkını yok sayar. grep bir şey bulamazsa hata
  vermez, sessiz kalır. O zaman önce -i ile denemek gerekir.

### with ile kilitleme
- `with psm.read_write() as scene:` → Sahneyi kilitler, bloğun içinde
  değiştiririm, blok bitince kilit kendiliğinden açılır (hata olsa bile).
  try/finally'nin kısa hali. Soyunma kabini gibi.
- Kilitlemezsem: İki taraf aynı anda yazar, veri bozulabilir.
- Kilitleyip açmayı garanti etmezsem: Hata olunca kilit kapalı kalır, program donar.
- `read_only()`: Sadece bakacaksam. `read_write()`: Değiştireceksem.
## Collision object (kodla)

### Log'u alttan yukarı okumak
En alttaki satır SONUÇ, yukarı çıktıkça NEDEN. Her satırda "neden?" diye sor:
Failed to move → Planning failed → GOAL_STATE_INVALID → Found a contact
between 'obstacle_box' and 'wrist'. Cevap en üstteki satırda: bilek kutunun içinde.
GOAL = hedef pozun kendisi çarpışmada, yol değil. OMPL yol aramaya hiç başlamadı.

### grep virgül tuzağı
grep kullanımını yanlış kullanmamak için  <komut> | grep -i -E "<aranılacak kelime>|<aranılacak kelime>"
iki aranılacak kelime arasına virgül kullanılmaz virgülü de karakter olarak algılar. Virgül yerine dikey çizgi `|` kullanılmalıdır.
### grep (ek)
- grep kelimenin parçasını da bulur: grep sadece o kelimeyi aramaz. İçinde o kelime geçen bütün kelimelere bakar. " <komut>| grep  asa" yazdığımızda  "masa" da buraya girer. 
- "İkili dosya eşleşiyor": grep veriyi yazdırmadı. Görünmez \0 karakterlerini görünce dosyayı metin değil ikili sandı, ve bu yüzden eşleşmeyi buldu ama satırı yazdırmadı

### RViz bizim kutuyu neden gördü?
Geçen derste RViz kutuyu bir kez yayınladı, ama bizim node o an henüz çalışmıyordu, bu yüzden mesajı kaçırdı. Dün yayınlayan bizim node'du, ve RViz zaten açık olduğu için yayını duydu. Log'daki [ready_home-1] ... Publishing maintained planning scene satırı bunu gösteriyor.
### RViz ve Kod kutu ekleme karşılaştırması.
- `ÖNCEKİ DERS`Kutuyu RViz'den ekledik.Publish eden Rviz'di.Kutuyu görmesi gereken bizim node'umuzdu.Fakat bizim node'umuz o an için kapalı olduğu için göremedi ve kutuyu sahnesine ekleyemedi.
- `BU DERS`Kutuyu kendi node'muz ile ekledik.Publish eden kendi node'muzdu.Kutuyu görmesi gereken bizim RViz'di.RViz o an  açık olduğu için gördü ve kutuyu sahneye ekledi.
### Ortam değişkenleri ve süreçler
- `locale`: Bilgisayarın hangi temel ayarlarda çalıştırıldığını gösterir.
- `export X=değer`: bu terminal ve onun başlattığı programlar için x'e değer atar.
- `bash -c '...'`: Tırnak içindeki yazılan komutu yeni bir çocuk programda çalıştırır.
- `printenv X`: X değişkeninin değerini yazdırır.
- `pgrep -f <ad>`: process grep demektir. Çalışan programlar arasında arama yapar. Ve o programın ID'sini bize verir.
- `/proc/<PID>/environ`: Bu dosya PID'i verilen programın ortam değişkenlerini tutar.
- `tr '\0' '\n'`: Yukarıdaki komut görünmez bir karakterlerle ayrılmış şekilde yan yana yazılıdır. Bu komut o görünmez karakterleri satır sonuna çevirir ve daha okunabilir yapıya döner.

## Locale deneyi
Soru: Terminal tr_TR iken launch içindeki LC_NUMERIC=C kazanır mı?
Kural: lokal terminalde yazılan ayar launch içinde değiştirilebilir. Ama sadece launch içinde ve launch'un başlattığı programlarda çalışır.
Kanıt: cat /proc/<PID>/environ | tr '\0' '\n' | grep LC_NUMERIC ile move_group'a baktım: LC_NUMERIC=C. Aynı terminalde locale: tr_TR.UTF-8.
Sonuç: Evet, launch kazanır. Ama sadece kendi başlattığı programlar için. Terminal Türkçe kalır.

## Çarpışma: başlangıç mı, hedef mi, yol mu?
- CheckStartStateCollision failed: Kol şu an engele değiyor.
- GOAL_STATE_INVALID: Kol hedefte engele değiyor.
- ValidateSolution ... Invalid states: Kol YOLDA bir noktada engele değiyor.
  OMPL'in yolunu daha sık noktalarla tekrar kontrol eder, bulursa yolu reddeder.

## Kontrol deneyi
(Kutu uzakta 6,7 sn, ortada 9,5 sn. Neden iki deney gerekti?)
Kutuyu uzaklaştırıp engele takılmadan ne kadar sürede olduğunu bulduk ve kutuyu tam yol üstüne koyup engelden kaçtığındaki süre arttıysa demek ki engele göre yeni bir yol çiziyor. Biraz daha uzun sürüyor.

## Forward Kinematics (FK)
- FK ne sorusuna cevap verir: Açıları belli olan kollardan elin konumuna nasıl ulaşırım?
- İki kural: açılar toplanır, konumlar uç uca eklenir.
- cos / sin neyi verir: uzunlukla çarpınca x'e ve y'ye düşen payı verir
- Doğrulama: ready ve home, kendi kodum = tf2_echo
- Düştüğüm tuzak: Eklem 0 iken kolun düz olduğunu sandım. Bu robotta 0
  duruşunda parçalar katlı, her parçanın bir başlangıç yönü var.

## OMPL yol kontrolü sıklığı
- Sorun: OMPL yolu seyrek kontrol ediyor, ValidateSolution reddediyordu.
- Ayar: `longest_valid_segment_fraction` 0.01 → 0.002 (ready_home.yaml)
- Ölçüm (20 hareket, el kutunun altındaki 0 duruşundan): 8 ret → 1 ret
- `home`'dan aynı ölçüm: 0 ret. Mesafe değil, hareketin zor olması (başlangıç pozisyonundan istenilen pozisyona) önemliymiş.
- Çok küçültmemenin sebebi: Çok fazla adım olur, iş uzar.
- Tuzak: so_arm_commander'ın YAML'ı install'a kopyalanıyor, değişince build şart. Yoksa eski değer okunur. --symlink-install ile build almazsam YAML kopyalanır, değişiklik build'siz görünmez.

### grep -i ve Türkçe i
- tr_TR'de grep -i invalid, "Invalid" satırını bulmaz, çünkü grep ile birlikte -i kullansak bile "i" ile "İ" ve "ı" ile "I" eşleşiyor ve "I" bulunamıyor.
- Çözüm: LC_ALL=C grep -i ...(grep komutunu ingilizce olarak başlatacağız )

## remove_obstacle
- Test: kutu varken ready 5 kez RED, kutu kalkınca BAŞARILI.
- Hata: Yanlış id'de "Removed" yazıyordu ama silinmemişti. Çözüm: knows_frame_transform(object_id) komutu ile sahnede cisim olup olmadığını kontrol ettik. Cisim varsa sildik, yoksa hata mesajı yazdık.
- OBSTACLE_ID sabitinin sebebi: Ad tek yerde dursun, yanlış yazılırsa sessizce geçmesin, hemen hata versin.