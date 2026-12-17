/* Kleines, eigenes Unterschriftenfeld (ersetzt signature_pad vom CDN – keine Datenübertragung an Dritte). */
(function () {
  "use strict";

  function SignatureField(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.drawing = false;
    this.empty = true;
    this.resize();

    var self = this;
    canvas.style.touchAction = "none";
    canvas.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      canvas.setPointerCapture(e.pointerId);
      self.drawing = true;
      var p = self.pos(e);
      self.ctx.beginPath();
      self.ctx.moveTo(p.x, p.y);
      self.ctx.lineTo(p.x + 0.1, p.y + 0.1);
      self.ctx.stroke();
      self.empty = false;
    });
    canvas.addEventListener("pointermove", function (e) {
      if (!self.drawing) return;
      e.preventDefault();
      var p = self.pos(e);
      self.ctx.lineTo(p.x, p.y);
      self.ctx.stroke();
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (evt) {
      canvas.addEventListener(evt, function () { self.drawing = false; });
    });
  }

  SignatureField.prototype.resize = function () {
    var ratio = Math.max(window.devicePixelRatio || 1, 1);
    var w = this.canvas.offsetWidth || 350;
    var h = this.canvas.offsetHeight || 150;
    this.canvas.width = w * ratio;
    this.canvas.height = h * ratio;
    this.ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    this.ctx.lineWidth = 2.2;
    this.ctx.lineCap = "round";
    this.ctx.lineJoin = "round";
    this.ctx.strokeStyle = "#111";
    this.empty = true;
  };

  SignatureField.prototype.pos = function (e) {
    var r = this.canvas.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };

  SignatureField.prototype.clear = function () {
    this.ctx.save();
    this.ctx.setTransform(1, 0, 0, 1, 0, 0);
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.ctx.restore();
    this.empty = true;
  };

  SignatureField.prototype.isEmpty = function () { return this.empty; };
  SignatureField.prototype.toDataURL = function () { return this.canvas.toDataURL("image/png"); };

  window.SignatureField = SignatureField;
})();
