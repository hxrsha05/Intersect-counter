// Flowing lines, adapted from "login-03" by Mohammad Shehadeh (Hirael, MIT licence: vendor/HIRAEL-LICENSE).
function drawLines() {
  for (const svg of document.querySelectorAll('svg.lines:empty')) {
  for (const side of [1, -1]) {
    for (let i = 0; i < 36; i++) {
      const x = n => n - i * 5 * side, y = n => n - i * 6;
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', `M${-x(380)} ${-(189 + i * 6)}C${-x(380)} ${-(189 + i * 6)} ${-x(312)} ${y(216)} ${x(152)} ${y(343)}C${x(616)} ${y(470)} ${x(684)} ${y(875)} ${x(684)} ${y(875)}`);
      path.setAttribute('pathLength', '1');
      path.style.strokeWidth = .5 + i * .03;
      path.style.opacity = .08 + i * .018;
      path.style.stroke = side > 0 ? '#ff8a7a' : '#8b9bff';
      path.style.animationDuration = 14 + (i * 7 % 11) + 's';
      path.style.animationDelay = -(i * 13 % 20) + 's';
      svg.appendChild(path);
    }
  }
}
}
drawLines();
