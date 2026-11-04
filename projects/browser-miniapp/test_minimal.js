var App = function() {};
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function() {
  var page = new $falcon.Page();
  page.onLoad = function() {
    var root = document.getElementById('root');
    if (!root) {
      root = document.createElement('div');
      document.body.appendChild(root);
    }
    root.innerHTML = '<div style="font-size:40px;color:red;text-align:center;margin-top:100px;">HELLO</div>';
  };
  this.openPage('main', page);
};
$falcon.addApp('test', new App());
