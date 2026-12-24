import React, { useState } from 'react';
import { Button, Divider, Dropdown, Form, Header, Input, Menu, Message, Modal, Tab } from 'semantic-ui-react';
import { language, t } from '../i18n';
import { evaluate } from './conditions';

interface Setting {
  id?: string;
  type: string;
  label: string;
  default?: string;
  option?: string;
  range?: string;
  action?: string;
  visible?: string;
  enable?: string;
  subsetting?: boolean;
  options?: string[];
  value: string;
  secret?: boolean;
  has_value?: boolean;
}

interface Category {
  label: string;
  settings: Setting[];
}

interface Settings {
  source: string;
  categories: Category[];
}

const errorOf = async (response: Response) => (await response.text()) || response.statusText;

interface FieldProps {
  s: Setting;
  value: string;
  enabled: boolean;
  onChange: (value: string) => void;
  onAction: () => Promise<void>;
}

const SettingField = ({ s, value, enabled, onChange, onAction }: FieldProps): JSX.Element | null => {
  const [running, setRunning] = useState(false);
  const disabled = !enabled;
  switch (s.type) {
    case 'lsep':
      return <Header as="h4" dividing content={s.label} />;
    case 'sep':
      return <Divider />;
    case 'bool':
      return (
        <Form.Checkbox
          toggle
          label={s.label}
          checked={value === 'true'}
          disabled={disabled}
          onChange={(_e, d) => onChange(String(!!d.checked))}
        />
      );
    case 'enum':
    case 'select':
      return (
        <Form.Field disabled={disabled}>
          <label>{s.label}</label>
          <Dropdown
            selection
            search={(s.options?.length ?? 0) > 10}
            value={value}
            options={(s.options ?? []).map((o, i) => ({ key: o + i, text: o, value: s.type === 'enum' ? String(i) : o }))}
            onChange={(_e, d) => onChange(String(d.value))}
          />
        </Form.Field>
      );
    case 'slider': {
      const [min, step, max] = (s.range ?? '0,1,100').split(',');
      return (
        <Form.Field disabled={disabled}>
          <label>
            {s.label}: {value}
            {s.option === 'percent' ? '%' : ''}
          </label>
          <input type="range" min={min} step={step} max={max} value={value} onChange={(e) => onChange(e.target.value)} />
        </Form.Field>
      );
    }
    case 'number':
      return <Form.Input type="number" label={s.label} value={value} disabled={disabled} onChange={(_e, d) => onChange(String(d.value))} />;
    case 'action':
      return (
        <Form.Field disabled={disabled}>
          <Button
            type="button"
            basic
            loading={running}
            content={s.label}
            onClick={async () => {
              setRunning(true);
              await onAction();
              setRunning(false);
            }}
          />
          {value && <span className="setting-value">{value}</span>}
        </Form.Field>
      );
    default: // text, folder
      if (s.enable === 'false')
        return value ? <Form.Input label={s.label} value={value} readOnly /> : <p className="setting-note">{s.label}</p>;
      return (
        <Form.Field disabled={disabled}>
          <label>{s.label}</label>
          <Input
            type={s.secret ? 'password' : 'text'}
            placeholder={s.secret && s.has_value ? t('isSet') : s.default}
            value={value}
            onChange={(_e, d) => onChange(String(d.value))}
          />
        </Form.Field>
      );
  }
};

// Elementum's own settings, read from and saved to where Elementum keeps them: its Kodi or its settings file
const ElementumSettings = (): JSX.Element => {
  const [open, setOpen] = useState(false);
  const [settings, setSettings] = useState<Settings>();
  const [changes, setChanges] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<{ error: boolean; text: string }>();
  const [saving, setSaving] = useState(false);

  const load = async () => {
    const response = await fetch(`/webui/settings?lang=${language}`);
    if (response.ok) setSettings((await response.json()) as Settings);
    else setMessage({ error: true, text: await errorOf(response) });
  };

  const save = async () => {
    setSaving(true);
    const response = await fetch(`/webui/settings?lang=${language}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ values: changes }),
    });
    setSaving(false);
    if (!response.ok) return setMessage({ error: true, text: await errorOf(response) });
    setSettings((await response.json()) as Settings);
    setChanges({});
    setMessage({ error: false, text: t('settingsSaved') });
  };

  const close = () => {
    if (Object.keys(changes).length && !window.confirm(t('discardChanges'))) return;
    setOpen(false);
    setChanges({});
    setMessage(undefined);
  };

  const values: Record<string, string> = {};
  settings?.categories.forEach((c) => c.settings.forEach((s) => s.id && (values[s.id] = changes[s.id] ?? s.value)));

  const panes = (settings?.categories ?? []).map((c) => ({
    menuItem: c.label,
    render: () => (
      <Tab.Pane>
        <Form>
          {c.settings
            .filter((s) => evaluate(s.visible, values))
            .map((s, i) => (
              <div key={s.id ?? `${s.type}-${i}`} className={s.subsetting ? 'setting subsetting' : 'setting'}>
                <SettingField
                  s={s}
                  value={(s.id && values[s.id]) || ''}
                  enabled={s.enable !== 'false' && evaluate(s.enable, values)}
                  onChange={(v) => s.id && setChanges((ch) => ({ ...ch, [s.id!]: v }))}
                  // The action's dialogs come to this tab; it may change settings, so they are read again
                  onAction={async () => {
                    if (s.action) await fetch(s.action);
                    await load();
                  }}
                />
              </div>
            ))}
        </Form>
      </Tab.Pane>
    ),
  }));

  return (
    <Modal
      open={open}
      onOpen={() => {
        setOpen(true);
        void load();
      }}
      onClose={close}
      closeIcon
      size="large"
      trigger={<Menu.Item icon="setting" content={t('elementumSettings')} />}
    >
      <Modal.Header content={t('elementumSettings')} />
      <Modal.Content scrolling>
        {message && (
          <Message negative={message.error} positive={!message.error} content={message.text} onDismiss={() => setMessage(undefined)} />
        )}
        <Tab menu={{ fluid: true, vertical: true, tabular: true }} panes={panes} />
      </Modal.Content>
      <Modal.Actions>
        <Button onClick={close}>{t('close')}</Button>
        <Button positive loading={saving} disabled={!Object.keys(changes).length} onClick={() => void save()}>
          {t('save')}
        </Button>
      </Modal.Actions>
    </Modal>
  );
};

export default ElementumSettings;
