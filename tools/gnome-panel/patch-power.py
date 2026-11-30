#!/usr/bin/env python3
"""把「充电上限」焊进 gnome-control-center 的【电源】面板。

在源码树根目录执行：python3 patch-power.py
幂等：重复跑不会重复插。标记串是 CHARGE_LIMIT_PARAM。
"""
import io
import sys

C = "panels/power/cc-power-panel.c"
UI = "panels/power/cc-power-panel.ui"
MARK = "CHARGE_LIMIT_PARAM"

def read(p):
    return io.open(p, encoding="utf-8").read()

def write(p, s):
    io.open(p, "w", encoding="utf-8").write(s)

def sub_once(path, old, new, what):
    s = read(path)
    if new in s:
        print("SKIP %s（已有）" % what)
        return
    if old not in s:
        print("FAIL %s：锚点没找到" % what, file=sys.stderr)
        sys.exit(1)
    write(path, s.replace(old, new, 1))
    print("OK  %s" % what)


# ---------------------------------------------------------------- 1. 界面
ui_group = """            <child>
              <object class="AdwPreferencesGroup" id="battery_care_section">
                <property name="visible">False</property>
                <property name="title" translatable="yes">电池保养</property>
                <child>
                  <object class="AdwComboRow" id="charge_limit_row">
                    <property name="title" translatable="yes">充电上限</property>
                    <property name="subtitle" translatable="yes">充到这一档就停，掉 3% 再补；100% 表示不限制</property>
                  </object>
                </child>
              </object>
            </child>
"""

sub_once(UI,
         '            <child>\n              <object class="AdwPreferencesGroup" id="device_section">',
         ui_group + '            <child>\n              <object class="AdwPreferencesGroup" id="device_section">',
         "ui：battery_care_section")

# ---------------------------------------------------------------- 2. 头文件
sub_once(C,
         "#include <gio/gdesktopappinfo.h>",
         "#include <gio/gdesktopappinfo.h>\n#include <gio/gio.h>",
         "c：include gio")

# ---------------------------------------------------------------- 3. 成员
sub_once(C,
         "  AdwPreferencesGroup *battery_section;\n  AdwComboRow       *blank_screen_row;",
         "  AdwPreferencesGroup *battery_section;\n"
         "  AdwPreferencesGroup *battery_care_section;\n"
         "  AdwComboRow       *charge_limit_row;\n"
         "  AdwComboRow       *blank_screen_row;",
         "c：成员")

sub_once(C,
         "  GDBusProxy    *iio_proxy;",
         "  GtkStringList *charge_limit_model;\n"
         "  GSubprocess   *charge_limit_proc;\n"
         "  gboolean       charge_limit_updating;\n\n"
         "  GDBusProxy    *iio_proxy;",
         "c：状态成员")

# ---------------------------------------------------------------- 4. 绑定
sub_once(C,
         "  gtk_widget_class_bind_template_child (widget_class, CcPowerPanel, battery_section);",
         "  gtk_widget_class_bind_template_child (widget_class, CcPowerPanel, battery_section);\n"
         "  gtk_widget_class_bind_template_child (widget_class, CcPowerPanel, battery_care_section);\n"
         "  gtk_widget_class_bind_template_child (widget_class, CcPowerPanel, charge_limit_row);",
         "c：bind_template_child")

# ---------------------------------------------------------------- 5. 代码
impl = r'''/* ---- 充电上限 ---------------------------------------------------------
 *
 * 这台平板常插着当桌面用，一直顶 100% 会加速老化。dby_chg 驱动开了内核参数
 * /sys/module/dby_chg/parameters/limit_pct（50..100，100 = 不限制），迟滞 3%
 * 在驱动里做。写它要 root，所以走 pkexec matepad-charge-limit（那个脚本同时
 * 把值落盘到 /etc/matepad/charge.conf，开机由 service 再写回内核）。
 */

#define CHARGE_LIMIT_PARAM "/sys/module/dby_chg/parameters/limit_pct"
#define CHARGE_LIMIT_BIN   "/usr/local/sbin/matepad-charge-limit"
#define PKEXEC_BIN         "/usr/bin/pkexec"

static const gint charge_steps[] = { 50, 60, 70, 80, 90, 100 };

static gint
read_charge_limit (void)
{
  g_autofree gchar *contents = NULL;

  if (!g_file_get_contents (CHARGE_LIMIT_PARAM, &contents, NULL, NULL))
    return -1;

  return atoi (contents);
}

static void
refresh_charge_limit (CcPowerPanel *self)
{
  gint limit, index;

  limit = read_charge_limit ();

  if (limit < 0)
    {
      gtk_widget_set_visible (GTK_WIDGET (self->battery_care_section), FALSE);
      return;
    }

  gtk_widget_set_visible (GTK_WIDGET (self->battery_care_section), TRUE);

  index = (gint) G_N_ELEMENTS (charge_steps) - 1;
  for (guint i = 0; i < (guint) G_N_ELEMENTS (charge_steps); i++)
    {
      if (limit <= charge_steps[i])
        {
          index = (gint) i;
          break;
        }
    }

  self->charge_limit_updating = TRUE;
  adw_combo_row_set_selected (self->charge_limit_row, (guint) index);
  self->charge_limit_updating = FALSE;
}

static void
on_charge_limit_done (GObject      *source,
                      GAsyncResult *result,
                      gpointer      user_data)
{
  CcPowerPanel *self = CC_POWER_PANEL (user_data);
  g_autoptr(GError) error = NULL;

  g_subprocess_wait_check_finish (G_SUBPROCESS (source), result, &error);
  if (error != NULL)
    g_warning ("设置充电上限失败：%s", error->message);

  g_clear_object (&self->charge_limit_proc);
  refresh_charge_limit (self);
}

static void
on_charge_limit_changed (AdwComboRow *row,
                         GParamSpec  *pspec,
                         gpointer     user_data)
{
  CcPowerPanel *self = CC_POWER_PANEL (user_data);
  g_autofree gchar *value = NULL;
  g_autoptr(GError) error = NULL;
  guint selected;

  if (self->charge_limit_updating)
    return;

  selected = adw_combo_row_get_selected (row);
  selected = MIN (selected, (guint) G_N_ELEMENTS (charge_steps) - 1);
  value = g_strdup_printf ("%d", charge_steps[selected]);

  self->charge_limit_proc = g_subprocess_new (G_SUBPROCESS_FLAGS_STDOUT_SILENCE |
                                              G_SUBPROCESS_FLAGS_STDERR_SILENCE,
                                              &error,
                                              PKEXEC_BIN, CHARGE_LIMIT_BIN,
                                              value, NULL);
  if (self->charge_limit_proc == NULL)
    {
      g_warning ("起不了 %s：%s", CHARGE_LIMIT_BIN, error->message);
      refresh_charge_limit (self);
      return;
    }

  g_subprocess_wait_check_async (self->charge_limit_proc, NULL,
                                 on_charge_limit_done, self);
}

static void
setup_battery_care (CcPowerPanel *self)
{
  self->charge_limit_model = gtk_string_list_new (NULL);

  for (guint i = 0; i < (guint) G_N_ELEMENTS (charge_steps); i++)
    {
      g_autofree gchar *label = NULL;

      if (charge_steps[i] >= 100)
        label = g_strdup (_("100%（不限制）"));
      else
        label = g_strdup_printf (_("%d%%"), charge_steps[i]);

      gtk_string_list_append (self->charge_limit_model, label);
    }

  adw_combo_row_set_model (self->charge_limit_row,
                           G_LIST_MODEL (self->charge_limit_model));
  g_signal_connect (self->charge_limit_row, "notify::selected",
                    G_CALLBACK (on_charge_limit_changed), self);

  refresh_charge_limit (self);
}

'''

sub_once(C,
         "static void\ncc_power_panel_init (CcPowerPanel *self)\n{",
         impl + "static void\ncc_power_panel_init (CcPowerPanel *self)\n{",
         "c：函数实现")

# ---------------------------------------------------------------- 6. 调用
sub_once(C,
         "  setup_general_section (self);",
         "  setup_general_section (self);\n  setup_battery_care (self);",
         "c：init 里调用")

print("做完。")
