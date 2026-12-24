# wind_flight_advisor

風速、風向、気温、気圧をサブスクライブし、人力飛行機・軽飛行向けの向かい風成分、横風成分、密度高度、飛行可否の判定結果をパブリッシュする ROS 2 パッケージです。

## 動作環境

* OS: Ubuntu 24.04
* ROS 2: Jazzy Jalisco
* Python: 3.12

## 依存パッケージ

* `rclpy`
* `std_msgs`

## ノードとトピック

### `wind_advisor`

入力された気象データから風速成分と密度高度を算出し、1 秒ごとに飛行可否を配信します。

#### サブスクライブするトピック

| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/wind/speed` | `std_msgs/msg/Float64` | 風速 [m/s] |
| `/wind/direction` | `std_msgs/msg/Float64` | 風向 [deg] (0: 北, 90: 東, 180: 南, 270: 西) |
| `/env/temperature` | `std_msgs/msg/Float64` | 気温 [degC] |
| `/env/pressure` | `std_msgs/msg/Float64` | 気圧 [hPa] |

#### パブリッシュするトピック

| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/flight/headwind` | `std_msgs/msg/Float64` | 向かい風成分 [m/s] (追い風は負値) |
| `/flight/crosswind` | `std_msgs/msg/Float64` | 横風成分 [m/s] (絶対値) |
| `/flight/density_altitude` | `std_msgs/msg/Float64` | 密度高度 [m] |
| `/flight/advice` | `std_msgs/msg/String` | 飛行可否判定 (`GO` / `CAUTION` / `NO-GO`) |

#### パラメータ

* `runway_heading_deg` (既定値: `0.0`): 滑走・飛行方向 [deg]

## 実行方法

### 1. ノードの起動

```bash
$ ros2 run wind_flight_advisor wind_advisor