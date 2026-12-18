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
