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
1. Log'da önce ERROR seviyesindeki satırlara baktım.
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
- Launch dosyasındaki `name='ready_home'`, süreçteki bütün node'ları yeniden adlandırıyor (`-r __node:=ready_home`). Rclpy node'um da `ready_home` adını alıyor ve "Publisher already registered" uyarısı çıkıyor. Şimdilik zararsız, çözülecek.

## Fault injection test
- Deactivated arm_controller with `ros2 control set_controller_state arm_controller inactive`. Planning succeeded, execution returned ABORTED, and the sequence stopped before moving the gripper.

## Doğrulama ve güvenlik katmanları
- **Önce doğrula, sonra hareket et:** Dizideki her adımı (biçim, grup, poz) hareket başlamadan kontrol ediyorum. Hatalı bir adım varsa kol hiç kıpırdamıyor. Yoksa gerçek bir robotta kol yarım kalmış bir durumda kalabilir ya da etrafa zarar verebilir.
- **Savunma derinliği + DRY:** `is_valid_state` iki yerden çağrılıyor. `run_sequence` bütün diziyi baştan doğruluyor ("ya hep ya hiç"). `move_to_named_state` ise başka bir yerden çağrılırsa diye kendini ayrıca koruyor. Kontrol kodu tek fonksiyonda duruyor.
- **Grep tuzağı:** Test C'de `grep` filtresinde "not found" kelimesi yoktu, bu yüzden hata mesajı görünmedi. Hatayı kodda sandım, halbuki grep'teymiş. Ne arayacağımı bilmiyorsam önce filtresiz bakmalıyım.

