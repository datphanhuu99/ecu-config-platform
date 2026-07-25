const fs = require('fs');

function processFile(path, stylePath) {
  let content = fs.readFileSync(path, 'utf-8');
  
  // Remove old css import
  content = content.replace(/import\s+['"].*?\.css['"];\n/g, '');

  // replace className="something something-else"
  content = content.replace(/className="([^"]+)"/g, (match, p1) => {
    const classes = p1.trim().split(/\s+/).map(c => `'${c}'`).join(', ');
    return `className={cx(${classes})}`;
  });

  // Inject import
  if (!content.includes('classnames/bind')) {
    content = content.replace(/(import React.*?;\n)/, `$1import classNames from 'classnames/bind';\nimport styles from '${stylePath}';\n\nconst cx = classNames.bind(styles);\n`);
  }

  fs.writeFileSync(path, content);
}

processFile('src/components/configure/SendingCommandConfig.tsx', '../../assets/styles/CmdConfigPage.module.scss');
processFile('src/components/configure/ReceivingCommandConfig.tsx', '../../assets/styles/CmdConfigPage.module.scss');
processFile('src/pages/MonitorPage.tsx', '../assets/styles/MonitorPage.module.scss');
processFile('src/components/monitor/CommunicationLogs.tsx', '../../assets/styles/MonitorPage.module.scss');
processFile('src/components/monitor/ConnectionStatus.tsx', '../../assets/styles/MonitorPage.module.scss');
processFile('src/pages/SendingPage.tsx', '../assets/styles/SendingPage.module.scss');
