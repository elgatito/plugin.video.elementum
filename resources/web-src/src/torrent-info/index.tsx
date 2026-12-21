import prettyBytes from 'pretty-bytes';
import React, { useEffect, useState } from 'react';
import { Grid, GridColumn, GridRow, Tab } from 'semantic-ui-react';
import { ITorrent } from '../dataStructure';
import { getRefreshRate } from '../Services/settings';
import { t } from '../i18n';
import { TorrentFiles } from '../torrent-files';
import PieceMap from './piece-map';

interface ITorrentInfoItemProps {
  torrent: ITorrent;
}

const TorrentInfo = ({ torrent }: ITorrentInfoItemProps): JSX.Element => {
  const [piecesList, setPiecesList] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    setLoading(true);

    const getInfo = async () => {
      const regexp = new RegExp('Pieces:\\s+(?<pieces>.+?)\\n\\n', 'gs');
      const response = await fetch(`/info?torrentid=${torrent.id}&pieces=true&trackers=false`);
      const info = await response.text();
      const match = regexp.exec(info);
      if (!match || !match.groups) return;

      const { pieces } = match.groups;
      setPiecesList(
        pieces
          .split('\n')
          .map((p) => p.trim())
          .join(''),
      );

      setLoading(false);
    };

    void getInfo();
    const intervalHandle = setInterval(() => void getInfo(), getRefreshRate());
    return () => clearInterval(intervalHandle);
  }, [torrent.id]);

  const panes = [
    {
      menuItem: { key: 'general', content: t('general') },
      render: () => (
        <Tab.Pane>
          <Grid>
            <GridRow>
              <GridColumn>
                <div>
                  <b>{t('name')}:</b> {torrent.name}
                </div>
                <div>
                  <b>{t('size')}:</b> {torrent.size}
                </div>
                <div>
                  <b>{t('completed')}:</b> {torrent.progress.toFixed(2)}%
                </div>
                <div>
                  <b>{t('seedTime')}:</b> {torrent.seeding_time}
                </div>
                <div>
                  <b>{t('seedTimeLimit')}:</b> {torrent.seed_time_limit}s
                </div>
                <div>
                  <b>{t('totalDownload')}:</b> {prettyBytes(torrent.total_download)}
                </div>
                <div>
                  <b>{t('totalUpload')}:</b> {prettyBytes(torrent.total_upload)}
                </div>
              </GridColumn>
            </GridRow>
          </Grid>
        </Tab.Pane>
      ),
    },
    {
      menuItem: { key: 'files', content: t('files') },
      render: () => (
        <Tab.Pane>
          <TorrentFiles key={torrent.id} torrentId={torrent.id} />
        </Tab.Pane>
      ),
    },
    {
      menuItem: { key: 'pieces', content: t('pieces') },
      render: () => (
        <Tab.Pane loading={loading}>
          <PieceMap pieces={piecesList} />
        </Tab.Pane>
      ),
    },
  ];

  return (
    <>
      <Tab panes={panes} />
    </>
  );
};

export default TorrentInfo;
