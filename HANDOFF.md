# SO-ARM100 / `so100_moveit_config` — Yapay Zeka Devir Notu

> **Son güncelleme:** 17 Aralık 2026  
> **Son doğrulama:** 3 Aralık 2026  
> **Durum:** Ana hata çözüldü, demo çalışıyor. Zorunlu bekleyen iş yok.

---

## 1. Kısa özet (TL;DR)

- ROS 2 **Jazzy** üzerinde `so_arm100` robotu için MoveIt 2 demo'su çalışıyor.
- Ana sorun çözüldü: RViz'de `loadRobotModel` aşamasında çıkan **parametre tipi hatası** artık yok.
- Kök neden YAML/URDF değil, **Türkçe yerel ayarı (`LC_NUMERIC=tr_TR.UTF-8`)** idi. Qt/RViz, `rclcpp::init()` öncesinde ondalık ayırıcıyı virgüle çevirdiği için `1.0` gibi float değerler string olarak parse ediliyordu.
- Düzeltme iki launch dosyasına `SetEnvironmentVariable("LC_NUMERIC", "C")` eklenerek yapıldı.
- Build ve demo doğrulaması başarılı. Kalan uyarılar engelleyici değil.

---

## 2. Ortam ve çalışma alanı

| Öğe | Değer |
|---|---|
| ROS | ROS 2 Jazzy |
| Workspace | `/home/fatih-ubuntu/so_arm_ws` |
| MoveIt paketi | `src/so100_moveit_config` |
| Upstream varlıklar | `src/SO-ARM100` (mesh'ler buradan kullanılıyor) |
| Robot adı | `so_arm100` |
| MoveIt group'ları | `arm`, `gripper` |
| Demo komutu | `ros2 launch so100_moveit_config demo.launch.py` |
| Git | Workspace bir git deposu **değil**; değişiklikler versiyonlanmıyor |
| Display | `DISPLAY=:1`, X11 |

> **Not:** URDF içindeki mesh yolları **mutlak** (`file:///home/fatih-ubuntu/so_arm_ws/src/SO-ARM100/...`). Workspace taşınırsa mesh'ler bulunamaz.

---

## 3. Asıl sorun ve kök neden

### Hata metni

```text
Exception caught while processing action 'loadRobotModel':
parameter 'robot_description_planning.joint_limits.shoulder_pan.max_velocity'
has invalid type: Wrong parameter type, parameter
{robot_description_planning.joint_limits.shoulder_pan.max_velocity}
is of type {double}, setting it to {string} is not allowed.
```

### Neden oluyordu?

1. Sistem yereli: `LANG=tr_TR.UTF-8`, `LC_NUMERIC="tr_TR.UTF-8"` → ondalık ayırıcı `,`.
2. RViz/Qt, ROS başlamadan önce `setlocale()` çağırıyor.
3. `rcl_yaml_param_parser`, `max_velocity: 1.0` değerini bu locale ile **string** olarak okuyor.
4. MoveIt aynı parametreyi **double** olarak tanımladığı için tip çakışması oluşuyor.

### Kanıtlar (daha önce yapılan inceleme)

- GDB: RViz node'unun `joint_limits.shoulder_pan.max_velocity` override tipi `4` = `PARAMETER_STRING`, değer `"1.0"`.
- Aynı params dosyasıyla minimal bir `rclcpp` node'u parametreyi `3` = `PARAMETER_DOUBLE` görüyor.
- `LC_NUMERIC=C rviz2 ...` ile çalıştırıldığında hata kayboluyor ve robot modeli yükleniyor.
- Sorun `joint_limits.yaml` içeriğinde veya Python float tipinde **değil**.

### Yanlış çözümler (yapılmamalı)

- `joint_limits.yaml`'dan `max_velocity` satırlarını silmek → sadece semptomu gizler, diğer float parametrelerde hata tekrarlar.
- YAML değerlerini string'e çevirmek → MoveIt double beklediği için yine hata verir.
- Sadece RViz parametrelerini azaltmak → kırılgan.

---

## 4. Uygulanan düzeltme

İki dosya değiştirildi.

### 4.1 `src/so100_moveit_config/launch/demo.launch.py`

```python
from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_demo_launch


def generate_launch_description():
    moveit_config = MoveItConfigsBuilder("so_arm100", package_name="so100_moveit_config").to_moveit_configs()
    demo = generate_demo_launch(moveit_config)
    # RViz/Qt calls setlocale() before rclcpp::init(), so in locales that use a
    # comma as decimal separator (e.g. tr_TR.UTF-8) rcl_yaml_param_parser reads
    # values such as 1.0 as strings and MoveIt's double parameters fail to load.
    # Force the C numeric locale for the whole demo so YAML floats parse the same
    # way for every node.
    return LaunchDescription(
        [
            SetEnvironmentVariable("LC_NUMERIC", "C"),
            *demo.entities,
        ]
    )
```

### 4.2 `src/so100_moveit_config/launch/moveit_rviz.launch.py`

```python
from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_moveit_rviz_launch


def generate_launch_description():
    moveit_config = MoveItConfigsBuilder("so_arm100", package_name="so100_moveit_config").to_moveit_configs()
    rviz = generate_moveit_rviz_launch(moveit_config)
    # Qt changes the numeric locale before ROS parameters are parsed. In locales
    # such as tr_TR.UTF-8 (decimal comma) this makes rcl_yaml_param_parser read
    # floats like 1.0 as strings and MoveIt's double parameters are rejected.
    return LaunchDescription(
        [
            SetEnvironmentVariable("LC_NUMERIC", "C"),
            *rviz.entities,
        ]
    )
```

### Neden iki dosya?

- `demo.launch.py`, `moveit_rviz.launch.py`'yi include ediyor. Üst seviyedeki `SetEnvironmentVariable` tüm alt node'lara yayılır.
- `moveit_rviz.launch.py` ayrıca tek başına çalıştırılabildiği için kendi içinde de aynı ayar var.
- `--symlink-install` kullanıldığı için `install/` altındaki kopyalar kaynak dosyalara symlink; ayrıca kopyalamaya gerek yok.

### Davranışsal etki

- Tüm demo node'larında sayı formatı C locale ile yapılır.
- MoveIt parametreleri eksiksiz korunur; joint limitleri kaldırılmadı.
- Kullanıcı arayüzünde ondalık ayırıcı `.` olarak görünebilir; işlevsel sorun değil.

---

## 5. Build ve doğrulama

### Build

```bash
source /opt/ros/jazzy/setup.bash
source /home/fatih-ubuntu/so_arm_ws/install/setup.bash
cd /home/fatih-ubuntu/so_arm_ws
colcon build --symlink-install --packages-select so100_moveit_config
```

Sonuç:

```text
Summary: 1 package finished
```

### Demo çalıştırma

```bash
source /opt/ros/jazzy/setup.bash
source /home/fatih-ubuntu/so_arm_ws/install/setup.bash
ros2 launch so100_moveit_config demo.launch.py
```

### Başarı kriterleri

- Logda `invalid type` / `loadRobotModel` / `max_velocity` tip hatası **olmamalı**.
- RViz logunda şu satırlar görülmeli:

```text
[rdf_loader]: Loaded robot model in ... seconds
Loading robot model 'so_arm100'...
Starting planning scene monitor
```

### Son doğrulama sonucu (3 Aralık 2026)

- Demo launch: hata yok, RViz robot modelini ve planning scene'i yükledi.
- `moveit_rviz.launch.py` tek başına: tip hatası yok.
- Test logları `/tmp/opencode/demo_fix.log` ve `/tmp/opencode/rviz_fix.log` altındaydı; temp temizlenmiş olabilir, yeniden üretmek için yukarıdaki komutlar kullanılabilir.

### Hızlı geçici çözüm (kod değiştirmeden)

```bash
LC_NUMERIC=C ros2 launch so100_moveit_config demo.launch.py
```

### Eski hatayı tekrar üretmek istersen

`SetEnvironmentVariable` satırını geçici olarak kaldır veya:

```bash
LC_NUMERIC=tr_TR.UTF-8 ros2 launch so100_moveit_config demo.launch.py
```

---

## 6. Mevcut durum

- **Aktif hata yok.** Demo çalışıyor.
- Bekleyen zorunlu bir iş yok.
- Kaynak dosyalar son doğrulanan sürümle aynı.
- Workspace git altında değil; ileride değişiklik takibi için `git init` önerilir.

---

## 7. Kalan uyarılar ve olası düzeltmeler

| Uyarı | Neden | Olası düzeltme | Öncelik |
|---|---|---|---|
| `Link gripper has visual geometry but no collision geometry` | URDF'de `gripper` linkinde sadece `<visual>` var | Aynı mesh veya basit primitif ile `<collision>` ekle | Orta |
| `Link jaw has visual geometry but no collision geometry` | Aynı durum `jaw` linki için | `<collision>` ekle | Orta |
| `root link base has an inertia ... KDL does not support` | `base` linkinde `<inertial>` var | Dummy `base_footprint` linki ekle veya base inertia'yı kaldır | Düşük |
| `No 3D sensor plugin(s) defined for octomap updates` | Demo'da algılayıcı yok | Görmezden gel veya octomap/sensör plugin ekle | Düşük |
| `No action namespace specified for controller 'arm_controller'` | `moveit_controllers.yaml`'da `action_ns` yok | `action_ns: follow_joint_trajectory` ekle | Orta |
| Aynı uyarı `gripper_controller` için | Aynı neden | `action_ns` ekle | Orta |
| `position_controllers/GripperActionController` deprecated | Eski controller tipi | `parallel_gripper_controllers/GripperActionController` veya `joint_trajectory_controller` | Düşük |
| `Could not enable FIFO RT scheduling policy` | Kullanıcıda realtime izni yok | `ulimit -r`, `rtprio`/`memlock` limitleri; mock demo için gerekmez | Düşük |
| `class_loader ... namespace collision` | RViz plugin linking | RViz/Jazzy tarafında bilinen durum; işlevsel değil | Düşük |
| `/recognize_objects not available` | Demo'da perception yok | Beklenen davranış | Yok |
| Ara sıra controller overrun | Mock/CPU zamanlaması | Gerçek donanımda ayrıca değerlendirilir | Düşük |

### Not: `mock_components/GenericSystem`

URDF'deki `ros2_control` bloğu mock donanım kullanıyor:

```xml
<hardware>
  <plugin>mock_components/GenericSystem</plugin>
</hardware>
```

Yani demo gerçek servo kontrolü yapmıyor, simülasyon/mock davranış sergiliyor. Gerçek SO-ARM100 donanımına geçilecekse bu plugin'in gerçek hardware interface ile değiştirilmesi gerekir.

---

## 8. Olası sonraki adımlar

1. **Collision geometrisi:** `gripper` ve `jaw` linklerine `<collision>` ekle; MoveIt collision checking'i tamamlanır.
2. **Controller action namespace:** `config/moveit_controllers.yaml` içine `action_ns` ekle; uyarıları temizle.
3. **Gripper controller modernizasyonu:** deprecated controller tipini güncelle.
4. **Gerçek donanım:** `mock_components/GenericSystem` yerine gerçek servo/serial hardware plugin'i, kalibrasyon ve limit ayarları.
5. **URDF temizliği:** ROS 1 döneminden kalan `<transmission>` / `hardware_interface/PositionJointInterface` blokları ROS 2'de kullanılmıyor; kaldırılabilir.
6. **Mesh yolları:** Mutlak yolları `package://` veya `$(find ...)` yapısına taşımak taşınabilirlik sağlar.
7. **Git:** Workspace'i sürüm kontrolüne almak.

---

## 9. Önemli dosya haritası

| Dosya | Rol |
|---|---|
| `src/so100_moveit_config/launch/demo.launch.py` | Demo launch; locale düzeltmesi burada |
| `src/so100_moveit_config/launch/moveit_rviz.launch.py` | Tek başına RViz; locale düzeltmesi burada |
| `src/so100_moveit_config/config/joint_limits.yaml` | Joint limitleri; **değiştirilmedi**, doğru |
| `src/so100_moveit_config/config/ros2_controllers.yaml` | ros2_control controller tanımları |
| `src/so100_moveit_config/config/moveit_controllers.yaml` | MoveIt ↔ controller eşlemesi; `action_ns` eksik |
| `src/so100_moveit_config/config/so_arm100.urdf` | Robot modeli; collision ve mock hardware burada |
| `src/so100_moveit_config/config/so_arm100.srdf` | Group'lar, home state, end effector, collision disable |
| `src/so100_moveit_config/config/moveit.rviz` | RViz görünüm ayarları |
| `/opt/ros/jazzy/lib/python3.12/site-packages/moveit_configs_utils/launches.py` | `generate_demo_launch` / `generate_moveit_rviz_launch` kaynağı |

---

## 10. Başka bir AI için kritik uyarılar

1. **Sorunu YAML'de aramayın.** `joint_limits.yaml` doğru; hata locale kaynaklıydı.
2. **`LC_NUMERIC=C` satırlarını kaldırmayın.** Kaldırılırsa Türkçe locale'de hata geri döner.
3. **`SetEnvironmentVariable` sırası önemli.** İlgili node'lardan önce çalışmalı; mevcut yapıda en başta.
4. **Demo, `moveit_rviz.launch.py`'yi include eder.** Birini düzeltip diğerini atlamak standalone kullanımda hatayı bırakır.
5. **`--symlink-install`** sayesinde launch değişiklikleri rebuild sonrası otomatik yansır; yine de `colcon build` çalıştırmak doğrulama açısından iyi.
6. **Loglardaki `SIGTERM`/`exit code -15`** test sırasında `timeout` ile kapatmadan kaynaklanır; gerçek hata değildir.
7. **Mesh yolları mutlak**; workspace taşınırsa URDF'i güncellemek gerekir.

---

## 11. Hızlı komut özeti

```bash
# Ortam
source /opt/ros/jazzy/setup.bash
source /home/fatih-ubuntu/so_arm_ws/install/setup.bash

# Build
cd /home/fatih-ubuntu/so_arm_ws
colcon build --symlink-install --packages-select so100_moveit_config

# Demo
ros2 launch so100_moveit_config demo.launch.py

# Sadece RViz
ros2 launch so100_moveit_config moveit_rviz.launch.py

# Locale kontrolü
locale | grep -E "LANG|LC_NUMERIC"

# Geçici çözüm
LC_NUMERIC=C ros2 launch so100_moveit_config demo.launch.py
```
