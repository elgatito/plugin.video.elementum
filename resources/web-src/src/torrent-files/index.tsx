import { groupBy, partition } from 'lodash-es';
import prettyBytes from 'pretty-bytes';
import React, { useCallback, useEffect, useState } from 'react';
import { Checkbox, List, Modal, Segment } from 'semantic-ui-react';
import { getRefreshRate } from '../Services/settings';
import { t } from '../i18n';

interface ITorrentFile {
  index: number;
  path: string;
  size: number;
  download: boolean;
}

interface ITorrentFiles {
  switchable: boolean;
  files: ITorrentFile[];
}

interface IFileTreeProps {
  files: ITorrentFile[];
  depth?: number;
  disabled: boolean;
  onSwitch: (file: ITorrentFile) => void;
}

const FileTree = ({ files, depth = 0, disabled, onSwitch }: IFileTreeProps): JSX.Element => {
  const pathChunk = (f: ITorrentFile, i: number) => f.path.split('/')[i];
  const [nested, own] = partition(files, (f) => pathChunk(f, depth + 1) !== undefined);

  return (
    <List>
      {Object.entries(groupBy(nested, (f) => pathChunk(f, depth))).map(([folder, folderFiles]) => (
        <List.Item key={folder}>
          <List.Icon name="folder" />
          <List.Content>
            <List.Header>{folder}</List.Header>
            <FileTree files={folderFiles} depth={depth + 1} disabled={disabled} onSwitch={onSwitch} />
          </List.Content>
        </List.Item>
      ))}
      {own.map((f) => (
        <List.Item key={f.index}>
          <Checkbox
            toggle
            label={`${pathChunk(f, depth)} (${prettyBytes(f.size)})`}
            checked={f.download}
            disabled={disabled}
            onChange={() => onSwitch(f)}
          />
        </List.Item>
      ))}
    </List>
  );
};

interface ITorrentFilesProps {
  torrentId: string;
}

// Files of a torrent, with a switch for each one to download it or not
export const TorrentFiles = ({ torrentId }: ITorrentFilesProps): JSX.Element => {
  const [data, setData] = useState<ITorrentFiles>();
  // One change at a time
  const [switching, setSwitching] = useState(false);

  const load = useCallback(async () => {
    const response = await fetch(`/torrents/files/${torrentId}`);
    if (response.ok) setData((await response.json()) as ITorrentFiles);
  }, [torrentId]);

  useEffect(() => {
    void load();
    const intervalHandle = setInterval(() => void load(), getRefreshRate());
    return () => clearInterval(intervalHandle);
  }, [load]);

  const onSwitch = async (file: ITorrentFile) => {
    setSwitching(true);
    try {
      const response = await fetch(`/torrents/${file.download ? 'undownloadfile' : 'downloadfile'}/${torrentId}/${file.index}`);
      // Not loaded again: libtorrent applies the change a bit later, until then the daemon returns the previous state
      if (response.ok) {
        setData((d) => d && { ...d, files: d.files.map((f) => (f.index === file.index ? { ...f, download: !file.download } : f)) });
      }
    } finally {
      setSwitching(false);
    }
  };

  return (
    <Segment basic loading={!data}>
      <FileTree files={data?.files ?? []} disabled={switching || !data?.switchable} onSwitch={(f) => void onSwitch(f)} />
    </Segment>
  );
};

interface IChooseFilesModalProps {
  // Torrent to choose files of, the modal is closed without it
  torrentId?: string;
  onClose: () => void;
}

export const ChooseFilesModal = ({ torrentId, onClose }: IChooseFilesModalProps): JSX.Element => (
  <Modal open={!!torrentId} onClose={onClose} closeIcon>
    <Modal.Header>{t('selectFileToDownload')}</Modal.Header>
    <Modal.Content scrolling>{torrentId && <TorrentFiles torrentId={torrentId} />}</Modal.Content>
  </Modal>
);
