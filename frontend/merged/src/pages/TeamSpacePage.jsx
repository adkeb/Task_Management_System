import React from 'react';
import { useParams } from 'react-router-dom';

const TeamSpacePage = () => {
  const { teamId } = useParams();

  return (
    <div className="team-space-page">
      <h2>团队空间 (ID: {teamId})</h2>
      <p>这里将展示团队的任务和成员信息</p>
    </div>
  );
};

export default TeamSpacePage;
