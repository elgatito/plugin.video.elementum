import React, { useState } from 'react';
import { Button, Checkbox, Form, Input, List, Message, Modal } from 'semantic-ui-react';
import { t } from '../i18n';
import { UIAnswer, UIEvent } from './client';

interface Props {
  ev: UIEvent;
  error: string;
  onAnswer: (answer: UIAnswer) => void;
}

// Long lists, like languages, get a filter
const filterFrom = 10;

// One question of Elementum: a confirmation, a list, a text to enter or to read
const UiDialog = ({ ev, error, onAnswer }: Props): JSX.Element => {
  const [text, setText] = useState(typeof ev.default === 'string' ? ev.default : '');
  const [checked, setChecked] = useState<number[]>(ev.preselect ?? []);
  const [filter, setFilter] = useState('');
  const options = (ev.options ?? []).map((label, i) => ({ label, i })).filter((o) => o.label.toLowerCase().includes(filter.toLowerCase()));
  const toggle = (i: number) => setChecked((c) => (c.includes(i) ? c.filter((x) => x !== i) : [...c, i]));

  return (
    <Modal open size={ev.kind === 'text' ? 'large' : 'small'} onClose={() => onAnswer({ cancel: true })} closeIcon>
      <Modal.Header>{ev.title || 'Elementum'}</Modal.Header>
      <Modal.Content scrolling>
        {ev.message && <p className="ui-host-text">{ev.message}</p>}
        {ev.kind === 'select' && (ev.options?.length ?? 0) > filterFrom && (
          <Input fluid icon="search" placeholder={t('filter')} value={filter} onChange={(_e, d) => setFilter(String(d.value))} />
        )}
        {ev.kind === 'select' && (
          <List selection divided relaxed>
            {options.map((o) =>
              ev.multi ? (
                <List.Item key={o.i} onClick={() => toggle(o.i)}>
                  <Checkbox label={o.label} checked={checked.includes(o.i)} />
                </List.Item>
              ) : (
                <List.Item key={o.i} active={ev.preselect?.[0] === o.i} onClick={() => onAnswer({ selected: [o.i] })}>
                  {o.label}
                </List.Item>
              ),
            )}
          </List>
        )}
        {ev.kind === 'input' && (
          <Form onSubmit={() => onAnswer({ text })}>
            <Form.Input autoFocus type={ev.hidden ? 'password' : 'text'} value={text} onChange={(_e, d) => setText(String(d.value))} />
          </Form>
        )}
        {error && <Message negative content={error} />}
      </Modal.Content>
      <Modal.Actions>
        {ev.kind === 'confirm' && (
          <>
            <Button onClick={() => onAnswer({ yes: false })}>{t('no')}</Button>
            <Button primary autoFocus onClick={() => onAnswer({ yes: true })}>
              {t('yes')}
            </Button>
          </>
        )}
        {(ev.kind === 'input' || (ev.kind === 'select' && ev.multi)) && (
          <>
            <Button onClick={() => onAnswer({ cancel: true })}>{t('cancel')}</Button>
            <Button primary onClick={() => onAnswer(ev.kind === 'input' ? { text } : { selected: checked })}>
              {t('ok')}
            </Button>
          </>
        )}
        {ev.kind === 'select' && !ev.multi && <Button onClick={() => onAnswer({ cancel: true })}>{t('cancel')}</Button>}
        {ev.kind === 'text' && (
          <Button primary onClick={() => onAnswer({ yes: true })}>
            {t('close')}
          </Button>
        )}
      </Modal.Actions>
    </Modal>
  );
};

export default UiDialog;
