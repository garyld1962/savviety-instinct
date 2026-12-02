class Account {
  private total = 0;

  get balance(): number {
    return this.total;
  }

  set balance(value: number) {
    this.total = value;
  }

  static create(): Account {
    return new Account();
  }

  create(): Account {
    return Account.create();
  }

  deposit(amount: number): number {
    this.audit(amount);
    return external(amount);
  }

  audit(amount: number): void {
    console.log(amount);
  }
}
