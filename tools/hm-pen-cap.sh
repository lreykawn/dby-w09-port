#!/system/bin/sh
# 鸿蒙侧被动采集：笔（event3, huawei,ts_pen）与手指（event2, input_mt_wrapper）。
#
# 只读探针——不注入、不改参数、不要求人按指定点采样。正常用设备就有数据。
#
#   adb push tools/hm-pen-cap.sh /data/local/tmp/ && adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh arm'
#   adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh status'
#   adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh stop'
#   adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh pull'   # 拷到 /sdcard 方便 adb pull
#   adb pull /sdcard/hmcap/*.log .          # 注意用 *.log，别用目录名（会多套一层）
#
# 每个文件用 -c 限流（默认 40 万事件 ≈ 十几 MB），采够了自己退，不会撑满存储。

PEN=/dev/input/event3
FING=/dev/input/event2
OUT=/data/local/tmp
PENLOG=$OUT/hm-pen.log
FINGLOG=$OUT/hm-fing.log
COUNT=${COUNT:-400000}

case "$1" in
arm)
  sh "$0" stop >/dev/null 2>&1
  rm -f "$PENLOG" "$FINGLOG"
  nohup getevent -lt -c "$COUNT" "$PEN"  > "$PENLOG"  2>&1 < /dev/null &
  nohup getevent -lt -c "$COUNT" "$FING" > "$FINGLOG" 2>&1 < /dev/null &
  sleep 1
  echo "armed: pen=$(wc -c < "$PENLOG" 2>/dev/null) fing=$(wc -c < "$FINGLOG" 2>/dev/null) bytes"
  ;;
stop)
  for p in $(pidof getevent 2>/dev/null); do kill "$p" 2>/dev/null; done
  echo "stopped"
  ;;
status)
  echo "pen  log: $(ls -l "$PENLOG"  2>/dev/null | awk '{print $5" bytes  "$6" "$7" "$8}')"
  echo "fing log: $(ls -l "$FINGLOG" 2>/dev/null | awk '{print $5" bytes  "$6" "$7" "$8}')"
  echo "getevent: $(pidof getevent 2>/dev/null)"
  echo "--- pen 首行/末行"
  head -2 "$PENLOG" 2>/dev/null; tail -1 "$PENLOG" 2>/dev/null
  echo "--- fing 首行/末行"
  head -2 "$FINGLOG" 2>/dev/null; tail -1 "$FINGLOG" 2>/dev/null
  ;;
pull)
  mkdir -p /sdcard/hmcap
  cp "$PENLOG" "$FINGLOG" /sdcard/hmcap/ 2>/dev/null
  chmod 644 /sdcard/hmcap/*.log 2>/dev/null
  ls -l /sdcard/hmcap/
  ;;
*)
  echo "usage: $0 arm|stop|status|pull"
  ;;
esac
