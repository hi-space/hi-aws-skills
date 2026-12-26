// Remotion's render and studio servers listen on every network interface, so
// while they run anyone on the same network can read the project. This file is
// preloaded by scripts/remotion.mjs and keeps those servers on this computer.
const net = require('node:net');

const LOCAL = '127.0.0.1';
const isOpen = (host) => host === undefined || host === null || ['', '0.0.0.0', '::', '[::]', '::0'].includes(host);
const listen = net.Server.prototype.listen;

net.Server.prototype.listen = function (...args) {
  const [first] = args;
  if (first === undefined || typeof first === 'function') {
    args = [{port: 0, host: LOCAL}, ...args.filter((a) => typeof a === 'function')];
  } else if (typeof first === 'number' || (typeof first === 'string' && /^\d+$/.test(first))) {
    if (typeof args[1] === 'string') args[1] = isOpen(args[1]) ? LOCAL : args[1];
    else args.splice(1, 0, LOCAL);
  } else if (typeof first === 'object' && first.port !== undefined && isOpen(first.host)) {
    args[0] = {...first, host: LOCAL};
  }
  return listen.apply(this, args);
};
